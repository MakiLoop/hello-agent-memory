"""大模型接入：真实模式与回放模式。

实验里凡是需要“判断”的步骤（这句话值不值得记、新旧记忆是否矛盾、几条经历能归纳出什么、怎样回答问题……）
都交给大模型完成。运行实验时有两种模式：

- 真实模式：在 labs/.env 里填好接口地址、密钥和模型名（见 labs/.env.example），模型实时完成这些步骤；
- 回放模式：没有配置时自动进入。回放仓库里录好的一次真实运行（各实验 recordings/ 目录下的 JSON），
  程序走的代码路径和真实模式完全相同，只是模型的回复来自录制记录。

命令行参数：--replay 强制使用回放；--record 用真实模型运行并重新录制（维护者使用）。
"""
import atexit
import hashlib
import http.client
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

from .lang import EN, T

LABS = Path(__file__).resolve().parent.parent
KEYS = ("MEMLAB_LLM_BASE_URL", "MEMLAB_LLM_API_KEY", "MEMLAB_LLM_MODEL")


class LLMError(Exception):
    pass


def load_config():
    """读 labs/.env，再用同名环境变量覆盖。三项都齐了才返回配置，否则返回 None。"""
    cfg = {}
    env_file = LABS / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*([A-Z_]+)\s*=\s*(.*?)\s*$", line)
            if m and not line.lstrip().startswith("#"):
                cfg[m.group(1)] = m.group(2).strip("'\"")
    for k in KEYS:
        if os.environ.get(k):
            cfg[k] = os.environ[k]
    return cfg if all(cfg.get(k) for k in KEYS) else None


def _key(messages, tools, json_mode):
    blob = json.dumps({"messages": messages, "tools": tools, "json": json_mode}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _parse_json(text):
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        m = re.search(r"\{.*\}|\[.*\]", text or "", re.S)
        if not m:
            raise LLMError(T(f"模型没有返回 JSON：{(text or '')[:200]}", f"The model did not return JSON: {(text or '')[:200]}"))
        return json.loads(m.group(0))


class Client:
    """真实客户端、录制、回放共用的接口：complete() 返回 {"message": ..., "usage": ...}。"""
    model = "?"
    mode = "?"

    def complete(self, messages, tools=None, json_mode=False):
        raise NotImplementedError

    def chat(self, messages, **kw):
        return (self.complete(messages, **kw)["message"].get("content") or "").strip()

    def json(self, messages):
        return _parse_json(self.chat(messages, json_mode=True))


class LLM(Client):
    mode = "真实"

    def __init__(self, base_url, api_key, model, timeout=180, retries=5):
        self.base_url, self._key, self.model = base_url.rstrip("/"), api_key, model
        self.timeout, self.retries = timeout, retries

    def complete(self, messages, tools=None, json_mode=False):
        body = {"model": self.model, "messages": messages, "temperature": 0}
        if tools:
            body["tools"] = tools
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        for attempt in range(self.retries + 1):
            req = urllib.request.Request(self.base_url + "/chat/completions", data=data, headers={
                "Content-Type": "application/json", "Authorization": f"Bearer {self._key}",
                # 有的服务（例如经过 Cloudflare 的接口）会拒绝 Python 默认的 User-Agent
                "User-Agent": "memlab/1.0", "Accept": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    resp = json.loads(r.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as e:
                detail = e.read().decode("utf-8", "replace")[:300].replace(self._key, "***")
                if json_mode and e.code == 400 and "response_format" in body:      # 有的服务不支持 response_format
                    body.pop("response_format")
                    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
                    continue
                if e.code in (429, 500, 502, 503, 504) and attempt < self.retries:
                    time.sleep(min(30, 2 ** (attempt + 1)))
                    continue
                raise LLMError(explain_http(e.code, detail)) from None
            except (urllib.error.URLError, OSError, http.client.HTTPException) as e:    # 断网、超时、连接被重置等，等一会儿重试
                if attempt < self.retries:
                    time.sleep(min(30, 2 ** (attempt + 1)))
                    continue
                raise LLMError(T(f"连不上 {self.base_url}：{getattr(e, 'reason', e)}。请检查网络和 MEMLAB_LLM_BASE_URL。",
                                 f"Cannot reach {self.base_url}: {getattr(e, 'reason', e)}. Check your network and MEMLAB_LLM_BASE_URL.")) from None
        msg = resp["choices"][0]["message"]
        clean = {"role": "assistant", "content": msg.get("content") or ""}
        if msg.get("tool_calls"):
            clean["tool_calls"] = [{"id": c["id"], "type": "function",
                                    "function": {"name": c["function"]["name"], "arguments": c["function"]["arguments"]}}
                                   for c in msg["tool_calls"]]
        return {"message": clean, "usage": resp.get("usage") or {}}


def explain_http(code, detail):
    hints = {401: "密钥不对或已失效，请检查 MEMLAB_LLM_API_KEY。",
             403: "请求被拒绝：可能是密钥没有权限，或服务限制了访问。",
             404: "接口地址或模型名不对，请检查 MEMLAB_LLM_BASE_URL（通常以 /v1 结尾）和 MEMLAB_LLM_MODEL。",
             429: "请求太频繁或额度用完了，稍后再试。"}
    if EN:
        hints = {401: "The key is wrong or has expired; check MEMLAB_LLM_API_KEY.",
                 403: "The request was refused: the key may lack permission, or the service restricts access.",
                 404: "The endpoint or model name is wrong; check MEMLAB_LLM_BASE_URL (usually ending in /v1) and MEMLAB_LLM_MODEL.",
                 429: "Too many requests, or the quota is used up; try again later."}
        return f"HTTP {code}: {hints.get(code, 'The API returned an error.')} The service said: {detail}"
    return f"HTTP {code}：{hints.get(code, '接口返回错误。')} 服务返回：{detail}"


class Recorder(Client):
    """用真实模型运行，同时把每次请求和回复录下来，供回放模式使用。"""
    mode = "录制"

    def __init__(self, inner, path):
        self.inner, self.path, self.model = inner, path, inner.model
        self.items, self.lock, self.failed = [], threading.Lock(), False
        hook = sys.excepthook

        def on_error(*exc):                     # 运行出错时不保存，免得用半截记录覆盖原来完整的那份
            self.failed = True
            hook(*exc)
        sys.excepthook = on_error
        atexit.register(self.save)

    def complete(self, messages, tools=None, json_mode=False):
        out = self.inner.complete(messages, tools, json_mode)
        with self.lock:
            self.items.append({"key": _key(messages, tools, json_mode), "response": out})
        return out

    def save(self):
        if self.failed:
            print(T(f"\n[运行出错，没有保存录制记录；{self.path.name} 保持原样]", f"\n[The run failed, so the recording was not saved; {self.path.name} is unchanged]"))
            return
        if not self.items:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        meta = {"model": self.model, "recorded_at": datetime.now().strftime("%Y-%m-%d"), "calls": len(self.items)}
        self.path.write_text(json.dumps({"meta": meta, "items": self.items}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(T(f"\n[已录制 {len(self.items)} 次模型调用 → {self.path.relative_to(LABS.parent).as_posix()}]",
                f"\n[Recorded {len(self.items)} model calls → {self.path.relative_to(LABS.parent).as_posix()}]"))
        self.items = []


class Replayer(Client):
    """回放录制好的运行：同样的请求，返回当时模型给出的回复。"""
    mode = "回放"

    def __init__(self, path):
        data = json.loads(path.read_text(encoding="utf-8"))
        self.meta, self.model = data["meta"], data["meta"]["model"]
        self.table, self.lock = {}, threading.Lock()
        for it in data["items"]:
            self.table.setdefault(it["key"], []).append(it["response"])

    def complete(self, messages, tools=None, json_mode=False):
        with self.lock:
            queue = self.table.get(_key(messages, tools, json_mode))
            if not queue:
                raise LLMError(T("回放记录里没有这次请求：多半是改动了实验的数据或提示词。"
                                 "回放只能重现录制时的那次运行；想看改动后的效果，请按 labs/README.md 配置大模型，用真实模式运行。",
                                 "This request is not in the recording, most likely because the lab's data or prompts were changed. "
                                 "Replay can only reproduce the recorded run; to see the effect of your changes, configure a model as described in labs/README.en.md and run in live mode."))
            return queue.pop(0) if len(queue) > 1 else queue[0]


def connect(lab_dir, name="run"):
    """各实验开头调用：根据配置和命令行参数，返回真实 / 录制 / 回放客户端，并打印当前模式。"""
    force_replay, record = "--replay" in sys.argv, "--record" in sys.argv
    sys.argv[:] = [a for a in sys.argv if a not in ("--replay", "--record")]
    rec = Path(lab_dir) / "recordings" / (f"{name}.en.json" if EN else f"{name}.json")     # 英文模式用英文的录制
    cfg = None if force_replay else load_config()
    if cfg:
        live = LLM(cfg["MEMLAB_LLM_BASE_URL"], cfg["MEMLAB_LLM_API_KEY"], cfg["MEMLAB_LLM_MODEL"])
        if record:
            print(T(f"录制模式：用 {live.model} 实时运行，并把模型的回复录进 {rec.relative_to(LABS.parent).as_posix()}\n",
                    f"Record mode: running live with {live.model} and recording the model's replies to {rec.relative_to(LABS.parent).as_posix()}\n"))
            return Recorder(live, rec)
        print(T(f"真实模式：模型调用发往 {live.model}，每次运行的结果可能不同。加 --replay 改用录制的回复。\n",
                f"Live mode: model calls go to {live.model}, so results may differ from run to run. Add --replay to use the recorded replies instead.\n"))
        return live
    if record:
        sys.exit(T("--record 需要真实模型：请先按 labs/README.md 配置 labs/.env，并用 python labs/check.py 确认能连通。",
                   "--record needs a live model: configure labs/.env as described in labs/README.en.md, and check the connection with python labs/check.py."))
    if not rec.exists():
        sys.exit(T("没有配置大模型，也找不到回放记录。请按 labs/README.md 的说明配置 labs/.env。",
                   "No model is configured and no recording was found. Configure labs/.env as described in labs/README.en.md."))
    client = Replayer(rec)
    if EN:
        how = "" if force_replay else " Configure labs/.env to switch to live mode; see labs/README.en.md."
        print(f"Replay mode: using model replies recorded with {client.model} on {client.meta['recorded_at']}; no model is called.{how}\n")
        return client
    how = "" if force_replay else "配置 labs/.env 后改为真实模式，见 labs/README.md。"
    print(f"回放模式：使用 {client.meta['recorded_at']} 以 {client.model} 录制的模型回复，不调用模型。{how}\n")
    return client


def run_agent(client, messages, tools, handlers, max_rounds=8, on_call=None):
    """最小的工具调用循环：模型要调用工具就执行并把结果交回，直到它给出最终回复。返回 (回复, 消息列表, usage 列表)。"""
    usages = []
    for _ in range(max_rounds):
        out = client.complete(messages, tools=tools)
        usages.append(out["usage"])
        msg = out["message"]
        messages = messages + [msg]
        if not msg.get("tool_calls"):
            return msg.get("content", "").strip(), messages, usages
        for call in msg["tool_calls"]:
            name = call["function"]["name"]
            try:
                args = json.loads(call["function"]["arguments"] or "{}")
            except ValueError:
                args = {}
            result = handlers[name](**args) if name in handlers else T(f"错误：没有名为 {name} 的工具", f"Error: there is no tool named {name}")
            if on_call:
                on_call(name, args, result)
            messages = messages + [{"role": "tool", "tool_call_id": call["id"], "content": result}]
    return T("（达到最大轮数，模型没有给出最终回复）", "(Reached the maximum number of rounds without a final reply from the model)"), messages, usages


def cached_tokens(usage):
    return (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or usage.get("prompt_cache_hit_tokens") or 0
