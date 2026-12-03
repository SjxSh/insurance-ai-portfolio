import httpx
import asyncio
import time
t0 = time.time()

async def test():
    async with httpx.AsyncClient(timeout=60) as c:
        async with c.stream(
            "POST",
            "http://127.0.0.1:8000/chat/stream",
            json={"question": "用三句话解释保险里的等待期"},
        ) as resp:
            if resp.status_code != 200:     #流前拦截
                body = await resp.aread()  # 非流式错误体，直接整段读出来
                print("HTTP", resp.status_code, body.decode())
                return
            async for line in resp.aiter_lines():
                if line.startswith("data: "):
                    payload = line[6:]
                    if payload == "[DONE]":     #结束哨兵
                        print("\n--- DONE ---")
                        break
                    import json
                    obj = json.loads(payload)
                    if "content" in obj:        #正常内容
                        print(f"[{time.time() - t0:.2f}s]", obj["content"], end="", flush=True) # ★ flush=True 缺了会被本地缓冲住
                    elif "usage" in obj:        #token统计
                        u = obj["usage"]
                        print(f"\n[USAGE] 输入:{u['prompt_tokens']} "
                              f"输出:{u['completion_tokens']} 总计:{u['total_tokens']}")
                    elif "error" in obj:        #流内错误
                        print(f"\n[ERROR] {obj['error']}")

asyncio.run(test())