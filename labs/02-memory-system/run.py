"""实验 2：从零搭一个记忆系统——四个组件、三条数据流

运行：python labs/02-memory-system/run.py            （默认异步写入）
      python labs/02-memory-system/run.py --sync     （同步写入，对比两种触发方式）
"""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.stdout.reconfigure(encoding="utf-8")

from memlab import MemorySystem, handoff, llm as llm_mod   # noqa: E402
from memlab.lang import EN, T                               # noqa: E402

BASE_SYSTEM = "你是一个编程助手，回答简洁。"

# 交接对比时，假设这一会话前面已经聊了几轮（每轮回答都比较长）。
# 接口一般只缓存 1000 多 token 以上的前缀，历史太短就看不出“前缀能不能复用”的差别
EARLIER = [
    ("商城的购物车页面加载有点慢，怎么排查？",
     "可以从三处入手：先用浏览器的性能面板录一次加载过程，看主线程上耗时最长的任务；再看网络面板里购物车接口的耗时，"
     "如果接口本身慢，就去服务端加日志定位是查询慢还是计算慢；最后检查首屏是不是一次性渲染了太多商品卡片，"
     "可以改成虚拟列表，只渲染可视区域内的条目。另外别忘了检查图片是否做了懒加载和合适的压缩，商品图往往是最大的资源。" * 2),
    ("虚拟列表有什么现成的库？",
     "React 生态里常用的有 react-window 和 react-virtualized，前者更轻量、API 更简单，适合大多数列表场景；"
     "后者功能更全，支持表格、网格和动态高度，但体积也更大。如果商品卡片高度不固定，需要用支持动态测量的版本，"
     "或者先估算一个平均高度、渲染后再修正。接入时注意给列表容器一个确定的高度，否则虚拟列表无法计算可视区域。" * 2),
    ("图片懒加载用原生的 loading=lazy 够吗？",
     "大多数情况下够用：现代浏览器都支持 img 的 loading=lazy，浏览器会根据视口距离自己决定何时加载，兼容性和性能都不错。"
     "需要更精细的控制时，比如提前多少像素开始加载、加载完成后做淡入动画，可以改用 IntersectionObserver 自己实现。"
     "另外记得给图片写上宽高或者 aspect-ratio，避免加载完成时页面跳动，影响 CLS 指标。" * 2),
    ("结算页的表单校验用什么方案比较好？",
     "推荐用 zod 定义校验规则，再配合 react-hook-form：zod 负责描述每个字段的类型和约束，比如手机号格式、地址长度、"
     "优惠码规则，react-hook-form 负责收集输入和触发校验，二者通过 resolver 连接。这样校验规则可以和后端共享同一份 schema，"
     "减少前后端规则不一致的问题。错误提示建议在字段失焦时显示，提交时再整体校验一次，避免用户一边输入一边被打断。" * 3),
    ("订单列表要不要做分页？",
     "订单量大的话建议做分页或者无限滚动。后台管理类页面用传统分页更合适，用户能跳到指定页、知道总量；"
     "面向消费者的订单列表更适合无限滚动，配合游标分页（用最后一条订单的时间和编号作为游标），比用页码偏移更稳定，"
     "不会因为中途有新订单插入而出现重复或遗漏。无论哪种方式，接口都要支持按状态和时间范围筛选，并给列表做骨架屏。" * 3),
    ("前端埋点怎么设计比较规范？",
     "建议先定一份埋点字典：每个事件有统一的命名规则（比如“页面_模块_动作”），列清楚触发时机和携带的属性。"
     "公共属性（用户编号、会话编号、页面路径、设备信息）由埋点 SDK 自动附加，业务属性由调用方传入。"
     "上报时做批量合并和失败重试，页面关闭前用 sendBeacon 把剩余的数据发出去。上线前在测试环境逐个核对事件和属性。" * 3),
]


if EN:
    BASE_SYSTEM = "You are a coding assistant. Keep your answers short and practical."
    EARLIER = [
        ("The cart page of our shop loads a bit slowly. How should I investigate?",
         "Start from three places. First, record a page load in the browser's Performance panel and look for the longest tasks on the main thread. "
         "Next, check how long the cart API takes in the Network panel; if the API itself is slow, add logging on the server to find out whether the query or the computation is slow. "
         "Finally, check whether the first screen renders too many product cards at once; switching to a virtual list that renders only the visible items helps. "
         "Also check that images are lazy-loaded and properly compressed, since product images are often the largest resources. " * 2),
        ("Are there ready-made libraries for virtual lists?",
         "In the React ecosystem, the common ones are react-window and react-virtualized. The former is lighter with a simpler API and suits most lists; "
         "the latter has more features, supporting tables, grids, and dynamic heights, but it is also larger. If product cards vary in height, use a version that supports dynamic measurement, "
         "or estimate an average height first and correct it after rendering. When integrating, give the list container a definite height, or the virtual list cannot compute the visible area. " * 2),
        ("Is the native loading=lazy good enough for lazy-loading images?",
         "In most cases, yes: modern browsers all support loading=lazy on img, and the browser decides when to load based on the distance to the viewport, with good compatibility and performance. "
         "When you need finer control, such as starting to load a certain number of pixels early or fading images in once they load, implement it yourself with IntersectionObserver. "
         "Also remember to give images a width and height or an aspect-ratio, so the page does not jump when they finish loading and hurt the CLS metric. " * 2),
        ("What's a good approach to form validation on the checkout page?",
         "I recommend defining validation rules with zod and pairing it with react-hook-form: zod describes each field's type and constraints, such as the phone number format, address length, "
         "and coupon code rules, while react-hook-form collects input and triggers validation, and the two connect through a resolver. That way the validation rules can share one schema with the backend, "
         "which reduces mismatches between frontend and backend rules. Show error messages when a field loses focus, and validate everything once more on submit, so users are not interrupted while typing. " * 3),
        ("Should the order list be paginated?",
         "With a large number of orders, use pagination or infinite scrolling. Traditional pagination suits admin pages better, since users can jump to a given page and see the total; "
         "infinite scrolling suits a consumer-facing order list, combined with cursor pagination (using the time and ID of the last order as the cursor), which is more stable than page offsets "
         "and does not produce duplicates or gaps when new orders are inserted along the way. Either way, the API should support filtering by status and time range, and the list should have a skeleton screen. " * 3),
        ("How should frontend event tracking be designed properly?",
         "Start with a tracking dictionary: every event follows a single naming convention (such as page_module_action), with its trigger and attached properties clearly listed. "
         "Common properties (user ID, session ID, page path, device information) are attached automatically by the tracking SDK, while business properties are passed in by the caller. "
         "Batch and retry uploads, and send any remaining data with sendBeacon before the page closes. Before launch, check every event and property one by one in the test environment. " * 3),
    ]


def title(s):
    if EN:
        print(f"\n{'━' * 4} {s} {'━' * max(4, 64 - len(s))}")
        return
    print(f"\n{'━' * 4} {s} {'━' * max(4, 60 - len(s) * 2)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sync", action="store_true", help="同步写入：每轮发言立刻写进记忆")
    client = llm_mod.connect(HERE, "run-sync" if "--sync" in sys.argv else "run")
    args = ap.parse_args()

    if EN:
        return main_en(client, args)
    sc = json.loads((HERE / "scenario.json").read_text(encoding="utf-8"))
    mem = MemorySystem(client, write_mode="sync" if args.sync else "async")
    uid = sc["user_id"]

    # ---------------------------------------------- 输入流与维护流
    for s in sc["sessions"]:
        if s.get("maintain"):
            title(f"后台维护 · {s['time']}")
            mem.maintain(s["time"])
            continue
        title(f"会话 {s['id']} · {s['time']} · 项目 {s['project']}")
        for i, text in enumerate(s["turns"], 1):
            print(f"用户：{text}")
            mem.observe(text, uid, s["project"], s["time"], f"{s['id']}#{i}")
        mem.end_session(s["time"])

    title("现在记忆库里有什么")
    for m in mem.store.all():
        print(("  " if m.valid else "  ✗ ") + f"#{m.id} [{m.scope}] [{m.kind}] {m.content}"
              + ("" if m.valid else f"  ——{m.invalid_reason}"))

    # ---------------------------------------------- 输出流：检索并作答
    results = []
    for q in sc["questions"]:
        title(f"提问 · {q['time']} · 项目 {q['project']}")
        print(f"用户：{q['text']}")
        print(f"  （书里说的：{q['expect']}）")
        hits = mem.recall(q["text"], uid, q["project"], q["time"])
        print(f"  [回答] {mem.answer(q['text'], hits, q['project'])}")
        results.append((q, hits))

    # ---------------------------------------------- 交接：三种注入位置，真实测量前缀缓存命中
    if args.sync:
        return
    title("记忆与上下文的交接：同一会话里连问三句，三种注入位置")
    print("  可复用前缀：这一轮请求的开头和上一轮完全相同的部分，前缀缓存最多能复用这么多（由注入位置决定）")
    print("  实际命中：接口返回的 cached_tokens。能不能命中还取决于服务的缓存策略，可能低于上限")
    asked = [x for x in results if x[0]["project"] == "shop-web"][:3]
    snapshot = mem.snapshot(uid, "shop-web", limit=5)
    earlier = [m for q, a in EARLIER for m in ({"role": "user", "content": q}, {"role": "assistant", "content": a})]
    for policy, desc in handoff.POLICIES.items():
        history, rows, prev = list(earlier), [], None
        for q, hits in asked:
            req = handoff.build_request(policy, BASE_SYSTEM, history, q["text"], hits, snapshot)
            reuse, size = handoff.reusable_prefix(prev, req)
            if client.mode != "回放" and prev:
                time.sleep(3)                    # 给服务一点时间建好上一轮的缓存
            out = client.complete(req)
            u = out["usage"]
            rows.append((u.get("prompt_tokens", 0), reuse / size if size else 0, llm_mod.cached_tokens(u)))
            history += [{"role": "user", "content": q["text"]}, {"role": "assistant", "content": out["message"]["content"]}]
            prev = req
        print(f"\n  {policy:<17} {desc}")
        for i, (p, r, c) in enumerate(rows, 1):
            print(f"  {'':<17} 第 {i} 轮：提示 {p} token，可复用前缀约 {r:.0%}，实际命中缓存 {c}（{c / p:.0%}）")

    # ---------------------------------------------- 治理：操作日志
    title("操作日志（可追溯、可回滚）")
    for r in mem.store.history():
        print(f"  {r['at']}  {r['op']:<10} #{r['memory_id']:<3} {r['detail']}")


def main_en(client, args):
    sc = json.loads((HERE / "scenario.en.json").read_text(encoding="utf-8"))
    mem = MemorySystem(client, write_mode="sync" if args.sync else "async")
    uid = sc["user_id"]

    # ---------------------------------------------- input flow and maintenance flow
    for s in sc["sessions"]:
        if s.get("maintain"):
            title(f"Background maintenance · {s['time']}")
            mem.maintain(s["time"])
            continue
        title(f"Session {s['id']} · {s['time']} · project {s['project']}")
        for i, text in enumerate(s["turns"], 1):
            print(f"User: {text}")
            mem.observe(text, uid, s["project"], s["time"], f"{s['id']}#{i}")
        mem.end_session(s["time"])

    title("What is in the memory store now")
    for m in mem.store.all():
        print(("  " if m.valid else "  ✗ ") + f"#{m.id} [{m.scope}] [{m.kind}] {m.content}"
              + ("" if m.valid else f"  — {m.invalid_reason}"))

    # ---------------------------------------------- output flow: retrieve and answer
    results = []
    for q in sc["questions"]:
        title(f"Question · {q['time']} · project {q['project']}")
        print(f"User: {q['text']}")
        print(f"  (What the book says should happen: {q['expect']})")
        hits = mem.recall(q["text"], uid, q["project"], q["time"])
        print(f"  [Answer] {mem.answer(q['text'], hits, q['project'])}")
        results.append((q, hits))

    # ---------------------------------------------- handoff: three injection positions, with real prefix cache measurements
    if args.sync:
        return
    title("Memory–context handoff: three questions in a row in one session, three injection positions")
    print("  Reusable prefix: the part of this turn's request that is identical to the start of the previous one; the prefix cache can reuse at most this much (set by the injection position)")
    print("  Actual hits: cached_tokens returned by the API. Whether the cache hits also depends on the service's caching policy, so it can be below the upper bound")
    asked = [x for x in results if x[0]["project"] == "shop-web"][:3]
    snapshot = mem.snapshot(uid, "shop-web", limit=5)
    earlier = [m for q, a in EARLIER for m in ({"role": "user", "content": q}, {"role": "assistant", "content": a})]
    for policy, desc in handoff.POLICIES.items():
        history, rows, prev = list(earlier), [], None
        for q, hits in asked:
            req = handoff.build_request(policy, BASE_SYSTEM, history, q["text"], hits, snapshot)
            reuse, size = handoff.reusable_prefix(prev, req)
            if client.mode != "回放" and prev:
                time.sleep(3)                    # give the service a moment to build the previous turn's cache
            out = client.complete(req)
            u = out["usage"]
            rows.append((u.get("prompt_tokens", 0), reuse / size if size else 0, llm_mod.cached_tokens(u)))
            history += [{"role": "user", "content": q["text"]}, {"role": "assistant", "content": out["message"]["content"]}]
            prev = req
        print(f"\n  {policy:<17} {desc}")
        for i, (p, r, c) in enumerate(rows, 1):
            print(f"  {'':<17} turn {i}: prompt {p} tokens, reusable prefix about {r:.0%}, actual cache hits {c} ({c / p:.0%})")

    # ---------------------------------------------- governance: the operation log
    title("Operation log (traceable and reversible)")
    for r in mem.store.history():
        print(f"  {r['at']}  {r['op']:<10} #{r['memory_id']:<3} {r['detail']}")


if __name__ == "__main__":
    main()
