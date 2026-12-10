"""记忆管理器（Manager）：负责记忆入库后的整个生命周期，让记忆保持准确、精简、可控。

两类工作：
- 写入时的“比对”（输入流第 4 步）：参照 Mem0 的做法，先找出与新记忆最相近的几条已有记忆，
  再让模型在新增（ADD）、更新（UPDATE）、不动（NOOP）、删除（DELETE）之间选择。
  更新时由模型写出补充了新细节的完整记忆，旧记忆标记失效而不删除；只有用户明确要求删除时才真删。
- 后台的“维护流”：失效（过期）、合并（几条经历归纳成规则，由模型完成）、遗忘、整理（容量上限）。
"""
from collections import defaultdict
from dataclasses import dataclass

from .lang import EN, T
from .store import Memory, parse_time
from .writer import Candidate
from .text import BM25

KIND = {"preference": "偏好", "fact": "事实", "lesson": "经历", "rule": "规则"}
if EN:
    KIND = {"preference": "preference", "fact": "fact", "lesson": "lesson", "rule": "rule"}

RECONCILE_PROMPT = """你是一个 AI 助手的记忆管理器。下面是一条新记忆，以及记忆库里与它最相近的几条已有记忆。请决定怎样处理这条新记忆：
- ADD：这是新的信息，和已有记忆既不重复也不冲突
- UPDATE：它和某条已有记忆说的是同一件事，带来了新的细节或变化（比如偏好或事实变了），需要把那条记忆改写成更新后的版本
- NOOP：已有记忆已经包含了这条信息，不必再写
如果新记忆是一条删除请求：
- DELETE：用户要求删除某条已有记忆
- NOOP：没有找到要删除的记忆

新记忆（{kind}）：{new}
已有记忆：
{existing}

UPDATE 时还要给出 content：更新后的完整记忆，一两句话。以新信息为准，同时保留旧记忆里仍然有用的信息（包括有意义的时间），变化本身也可以写进去（如“原来用 A，某日起改用 B”）。

只输出 JSON：{"op": "ADD 或 UPDATE 或 NOOP 或 DELETE", "target": 涉及的已有记忆编号（ADD 时为 null）, "content": "UPDATE 时更新后的完整记忆，其余情况为 null", "reason": "一句话理由"}"""

CONSOLIDATE_PROMPT = """下面是记忆库里同一位用户、同一个项目的几条经历。如果其中有几条反映的是同一个可以复用的经验，请把它们归纳成一条规则（一句话，祈使句）；彼此无关的经历不要硬凑。

{items}

只输出 JSON：{"rules": [{"from": [编号, ...], "rule": "……"}]}；没有可以归纳的就输出 {"rules": []}"""

RECONCILE_PROMPT_EN = """You are the memory manager of an AI assistant. Below is a new memory, followed by the existing memories in the store that are closest to it. Decide how to handle the new memory:
- ADD: it is new information that neither duplicates nor conflicts with existing memories
- UPDATE: it is about the same thing as an existing memory and brings new details or a change (for example, a preference or a fact has changed); that memory should be rewritten into an updated version
- NOOP: the existing memories already contain this information, so nothing needs to be written
If the new memory is a deletion request:
- DELETE: the user asks to delete an existing memory
- NOOP: no memory to delete was found

New memory ({kind}): {new}
Existing memories:
{existing}

For UPDATE, also give content: the complete updated memory, in one or two sentences. Take the new information as authoritative while keeping whatever in the old memory is still useful (including meaningful times); the change itself can be recorded too (e.g. "used A before, switched to B on such-and-such date").

Output JSON only: {"op": "ADD or UPDATE or NOOP or DELETE", "target": the number of the existing memory involved (null for ADD), "content": "the complete updated memory for UPDATE, otherwise null", "reason": "a one-sentence reason"}"""

CONSOLIDATE_PROMPT_EN = """Below are several experiences from the memory store, all from the same user and the same project. If some of them reflect the same reusable lesson, generalize them into one rule (one sentence, in the imperative); do not force unrelated experiences together.

{items}

Output JSON only: {"rules": [{"from": [number, ...], "rule": "..."}]}; if nothing can be generalized, output {"rules": []}"""
if EN:
    RECONCILE_PROMPT, CONSOLIDATE_PROMPT = RECONCILE_PROMPT_EN, CONSOLIDATE_PROMPT_EN


def line(m):
    if EN:
        return f"#{m.id} [{(m.created_at or '')[:10]} | {KIND.get(m.kind, m.kind)}] {m.content}"
    return f"#{m.id} [{(m.created_at or '')[:10]}｜{KIND.get(m.kind, m.kind)}] {m.content}"


@dataclass
class Decision:
    op: str            # ADD / UPDATE / NOOP / DELETE
    memory: Memory     # 新写入的记忆；NOOP / DELETE 时为命中的已有记忆
    reason: str = ""
    old: Memory = None # UPDATE 时被取代的旧记忆


class Manager:
    def __init__(self, store, llm, capacity=None, forget_below=0.05, neighbors=5, update="merge"):
        self.store, self.llm = store, llm
        self.update = update                # merge：更新时用模型写出的补充版；replace：直接用新记忆整条替换（实验 5 的对照组）
        self.capacity = capacity            # 每个作用域最多保留多少条有效记忆（None 表示不限）
        self.forget_below = forget_below    # 保留分低于它的记忆会被遗忘
        self.neighbors = neighbors          # 比对时取多少条最相近的已有记忆给模型看

    # ------------------------------------------------------------ 比对
    def reconcile(self, cand, user_id, project, now, source):
        proj = project if cand.scope == "project" else None
        existing = self.store.in_scope(user_id, project)
        near = self._neighbors(cand.content, existing)
        if not near:
            if cand.kind == "forget":
                return Decision("NOOP", None, T("记忆库里没有相关的记忆可删", "No related memory in the store to delete"))
            return Decision("ADD", self._add(cand, user_id, proj, now, source), T("记忆库里没有相近的记忆", "No similar memory in the store"))
        prompt = (RECONCILE_PROMPT.replace("{kind}", T("删除请求", "deletion request") if cand.kind == "forget" else KIND.get(cand.kind, cand.kind))
                  .replace("{new}", cand.content).replace("{existing}", "\n".join(line(m) for m in near)))
        d = self.llm.json([{"role": "user", "content": prompt}])
        op, reason = str(d.get("op", "ADD")).upper(), d.get("reason", "")
        target = next((m for m in near if str(m.id) == str(d.get("target")).lstrip("#")), None)
        if op == "DELETE" and target:
            self.store.delete(target.id, now, T(f"用户要求删除：{cand.content}", f"Deleted at the user's request: {cand.content}"))
            return Decision("DELETE", target, reason)
        if cand.kind == "forget":
            return Decision("NOOP", None, reason or T("没有找到要删除的记忆", "No memory to delete was found"))
        if op == "NOOP" and target:
            self.store.touch(target.id, now)
            return Decision("NOOP", target, reason)
        if op == "UPDATE" and target:
            merged = (d.get("content") if self.update == "merge" else None) or cand.content
            new = self._add(Candidate(merged, cand.kind, max(cand.importance, target.importance), cand.scope,
                                      cand.expires_at), user_id, proj, now, source)
            self.store.invalidate(target.id, now, T(f"被 #{new.id} 取代", f"Superseded by #{new.id}"), superseded_by=new.id)
            return Decision("UPDATE", new, reason, old=target)
        return Decision("ADD", self._add(cand, user_id, proj, now, source), reason)

    def _neighbors(self, text, existing):
        if not existing:
            return []
        idx = BM25()
        for m in existing:
            idx.add(m.id, m.content)
        by_id = {m.id: m for m in existing}
        return [by_id[i] for i, _ in idx.search(text, self.neighbors)]

    def _add(self, cand, user_id, proj, now, source):
        m = Memory(content=cand.content, kind=cand.kind, user_id=user_id, project=proj, importance=cand.importance,
                   created_at=now, source=source, expires_at=cand.expires_at, last_accessed=now)
        self.store.add(m, at=now)
        return m

    # ------------------------------------------------------------ 维护流
    def maintain(self, now):
        """返回 [(步骤, 说明)]，步骤为：失效 / 合并 / 遗忘 / 整理。"""
        report = []
        t = parse_time(now)

        # 失效：已经过期的记忆标记失效（检索时默认过滤，但不删除）
        for m in self.store.all(include_invalid=False):
            if m.expires_at and parse_time(m.expires_at) <= t:
                self.store.invalidate(m.id, now, T(f"已于 {m.expires_at} 过期", f"Expired at {m.expires_at}"))
                report.append((T("失效", "invalidate"), T(f"#{m.id} {m.content}（已过期）", f"#{m.id} {m.content} (expired)")))

        # 合并：同一作用域里的多条经历，交给模型判断能否归纳成规则（情景记忆 → 语义记忆）
        groups = defaultdict(list)
        for m in self.store.all(include_invalid=False):
            if m.kind == "lesson":
                groups[(m.user_id, m.project)].append(m)
        for (uid, proj), ms in groups.items():
            if len(ms) < 2:
                continue
            prompt = CONSOLIDATE_PROMPT.replace("{items}", "\n".join(line(m) for m in ms))
            by_id = {str(m.id): m for m in ms}
            for r in self.llm.json([{"role": "user", "content": prompt}]).get("rules", []):
                src = [by_id[str(i).lstrip("#")] for i in r.get("from", []) if str(i).lstrip("#") in by_id]
                if len(src) < 2 or not r.get("rule"):
                    continue
                rule = Memory(content=r["rule"], kind="rule", user_id=uid, project=proj,
                              importance=max(m.importance for m in src) + 1, created_at=now,
                              source=T("维护流·合并 ", "maintenance·merge ") + T("、", ", ").join(f"#{m.id}" for m in src), last_accessed=now)
                self.store.add(rule, at=now)
                for m in src:
                    self.store.invalidate(m.id, now, T(f"已归纳进规则 #{rule.id}", f"Generalized into rule #{rule.id}"))
                if EN:
                    report.append(("merge", f"{', '.join('#%d' % m.id for m in src)} → rule #{rule.id}: {rule.content}"))
                else:
                    report.append(("合并", f"{'、'.join('#%d' % m.id for m in src)} → 规则 #{rule.id}：{rule.content}"))

        # 遗忘：长期没有用到、又不太重要的记忆，保留分逐渐衰减，低于阈值就失效
        for m in self.store.all(include_invalid=False):
            if m.kind in ("rule", "preference"):
                continue
            if self.retention(m, t) < self.forget_below:
                self.store.invalidate(m.id, now, T("长期未使用，已遗忘", "Unused for a long time; forgotten"))
                report.append((T("遗忘", "forget"), f"#{m.id} {m.content}"))

        # 整理：每个作用域的有效记忆数超过上限时，按保留分从低到高淘汰
        if self.capacity:
            scopes = defaultdict(list)
            for m in self.store.all(include_invalid=False):
                scopes[(m.user_id, m.project)].append(m)
            for ms in scopes.values():
                for m in sorted(ms, key=lambda m: self.retention(m, t))[:max(0, len(ms) - self.capacity)]:
                    self.store.invalidate(m.id, now, T(f"超出容量上限 {self.capacity}，按保留分淘汰",
                                                       f"Over the capacity limit of {self.capacity}; evicted by retention score"))
                    report.append((T("整理", "organize"), f"#{m.id} {m.content}"))
        return report

    @staticmethod
    def retention(m, t):
        """保留分 = 重要性 ×（每天衰减 2%）^ 距上次使用的天数。"""
        last = parse_time(m.last_accessed or m.created_at)
        days = max(0.0, (t - last).total_seconds() / 86400)
        return m.importance / 10 * 0.98 ** days
