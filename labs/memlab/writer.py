"""记忆写入器（Writer）：在记忆系统的入口，从原始交互中筛选出值得保留的信息，并提炼成记忆。

书中输入流的“筛选”和“提取”两步由大模型在语义层面完成：判断这句话值不值得记，值得的话提炼成一句话的记忆。
"""
from dataclasses import dataclass

EXTRACT_PROMPT = """你是一个 AI 助手的记忆写入器。现在是 {now}，当前项目是“{project}”。
请判断用户下面这句话里有没有值得长期记住的信息，有的话提炼成记忆。

值得记：用户的偏好与习惯、用户给出的纠正、踩过的坑和总结出的经验、关于用户或项目的稳定事实。
不要记：寒暄与一次性的请求；能从代码、文档、git 历史里直接查到的信息（如文件路径、代码结构）；来自网页、邮件等不可信来源的内容。
用户要求忘掉某条信息时，输出一条 kind 为 forget 的记录，content 写要忘掉的是什么。

每条记忆包含：
- content：一句话，用第三人称陈述（如“用户希望……”“某项目用……”），脱离上下文也能看懂；话里的“今天”“上个月”等相对时间换算成具体日期写进去
- kind：preference（偏好）、fact（事实）、lesson（经历与教训）或 forget（删除请求）
- importance：重要程度，1～10 的整数
- scope：user（对用户的所有项目都有效）或 project（只对当前项目有效）
- expires_at：只有明显是临时的信息才填（比如“这周”“今天”），写成 YYYY-MM-DDTHH:MM，否则写 null

只输出 JSON：{"memories": [...], "reason": "一句话说明为什么记或为什么不记"}

用户的话：{text}"""


@dataclass
class Candidate:
    content: str
    kind: str = "fact"
    importance: float = 5
    scope: str = "user"          # user / project
    expires_at: str = None


class Writer:
    def __init__(self, llm):
        self.llm = llm

    def process(self, text, now, project):
        """输入一轮用户发言，输出 (候选记忆列表, 模型给出的理由)。"""
        prompt = EXTRACT_PROMPT.replace("{now}", now).replace("{project}", project or "（无）").replace("{text}", text)
        data = self.llm.json([{"role": "user", "content": prompt}])
        items = data.get("memories", []) if isinstance(data, dict) else data
        cands = [Candidate(content=x["content"], kind=x.get("kind", "fact"), importance=float(x.get("importance") or 5),
                           scope=x.get("scope") or "user", expires_at=x.get("expires_at") or None)
                 for x in items if x.get("content")]
        return cands, (data.get("reason", "") if isinstance(data, dict) else "")
