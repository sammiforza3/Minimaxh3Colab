"""Small Basic-Auth reverse proxy for ComfyUI HTTP and WebSocket traffic."""
import asyncio,base64,hmac,os
from aiohttp import ClientSession,ClientTimeout,WSMsgType,web

HOP={"connection","keep-alive","proxy-authenticate","proxy-authorization","te","trailers","transfer-encoding","upgrade"}

def authorized(request):
    header=request.headers.get("Authorization","")
    if not header.startswith("Basic "): return False
    try: decoded=base64.b64decode(header[6:],validate=True).decode("utf-8")
    except Exception: return False
    expected=os.environ["COMFY_AUTH_USERNAME"]+":"+os.environ["COMFY_AUTH_PASSWORD"]
    return hmac.compare_digest(decoded,expected)

def challenge():
    return web.Response(status=401,text="Authentication required",headers={"WWW-Authenticate":'Basic realm="Private ComfyUI", charset="UTF-8"',"Cache-Control":"no-store"})

async def pump(source,target):
    async for message in source:
        if message.type==WSMsgType.TEXT: await target.send_str(message.data)
        elif message.type==WSMsgType.BINARY: await target.send_bytes(message.data)
        elif message.type==WSMsgType.PING: await target.ping(message.data)
        elif message.type==WSMsgType.PONG: await target.pong(message.data)
        elif message.type in {WSMsgType.CLOSE,WSMsgType.CLOSED,WSMsgType.ERROR}: break

async def proxy(request):
    if not authorized(request): return challenge()
    upstream=f"http://127.0.0.1:{os.environ.get('COMFY_UPSTREAM_PORT','8188')}{request.rel_url}"
    headers={k:v for k,v in request.headers.items() if k.lower() not in HOP|{"host","authorization","content-length"}}
    timeout=ClientTimeout(total=None,sock_connect=30,sock_read=None)
    async with ClientSession(timeout=timeout) as session:
        if request.headers.get("Upgrade","").lower()=="websocket":
            downstream=web.WebSocketResponse(heartbeat=30); await downstream.prepare(request)
            async with session.ws_connect(upstream,headers=headers,heartbeat=30,max_msg_size=0) as upstream_ws:
                tasks=[asyncio.create_task(pump(downstream,upstream_ws)),asyncio.create_task(pump(upstream_ws,downstream))]
                done,pending=await asyncio.wait(tasks,return_when=asyncio.FIRST_COMPLETED)
                for task in pending: task.cancel()
            await downstream.close(); return downstream
        body=await request.read()
        async with session.request(request.method,upstream,headers=headers,data=body,allow_redirects=False) as response:
            response_headers={k:v for k,v in response.headers.items() if k.lower() not in HOP|{"content-length"}}
            downstream=web.StreamResponse(status=response.status,reason=response.reason,headers=response_headers); await downstream.prepare(request)
            async for chunk in response.content.iter_chunked(1024*1024): await downstream.write(chunk)
            await downstream.write_eof(); return downstream

def main():
    for key in ["COMFY_AUTH_USERNAME","COMFY_AUTH_PASSWORD"]:
        if not os.environ.get(key): raise RuntimeError(f"Missing {key}")
    app=web.Application(client_max_size=1024**3); app.router.add_route("*","/{path:.*}",proxy)
    web.run_app(app,host="127.0.0.1",port=int(os.environ.get("COMFY_PROXY_PORT","8190")),print=None,access_log=None)

if __name__=="__main__": main()
