import asyncio,base64,gzip,os
from aiohttp import ClientSession,CookieJar,WSMsgType,web
from bootstrap_core.auth_proxy import create_app

async def free_server(app):
    runner=web.AppRunner(app); await runner.setup(); site=web.TCPSite(runner,"127.0.0.1",0); await site.start(); port=site._server.sockets[0].getsockname()[1]; return runner,port

async def scenario(monkeypatch):
    received={}
    compressed=gzip.compress(b"window.COMFY_PROXY_TEST=true;")
    async def asset(request):
        received["origin"]=request.headers.get("Origin"); received["referer"]=request.headers.get("Referer")
        return web.Response(body=compressed,headers={"Content-Encoding":"gzip","Content-Type":"application/javascript"})
    async def websocket(request):
        ws=web.WebSocketResponse(); await ws.prepare(request)
        async for message in ws:
            if message.type==WSMsgType.TEXT: await ws.send_str("echo:"+message.data)
        return ws
    upstream=web.Application(); upstream.router.add_get("/asset.js",asset); upstream.router.add_get("/ws",websocket); upstream_runner,upstream_port=await free_server(upstream)
    monkeypatch.setenv("COMFY_AUTH_USERNAME","comfy"); monkeypatch.setenv("COMFY_AUTH_PASSWORD","secret-value"); monkeypatch.setenv("COMFY_AUTH_SESSION_TOKEN","session-value"); monkeypatch.setenv("COMFY_UPSTREAM_PORT",str(upstream_port)); monkeypatch.delenv("COMFY_INITIAL_WORKFLOW",raising=False)
    proxy_runner,proxy_port=await free_server(create_app()); base=f"http://127.0.0.1:{proxy_port}"; auth="Basic "+base64.b64encode(b"comfy:secret-value").decode()
    try:
        async with ClientSession(auto_decompress=False) as client:
            async with client.get(base+"/asset.js",headers={"Authorization":auth,"Origin":"https://public.trycloudflare.com","Referer":"https://public.trycloudflare.com/"}) as response:
                assert response.status==200; assert response.headers["Content-Encoding"]=="gzip"; assert await response.read()==compressed
                assert received=={"origin":f"http://127.0.0.1:{upstream_port}","referer":f"http://127.0.0.1:{upstream_port}/"}
            async with client.ws_connect(base+"/ws",headers={"Authorization":auth}) as ws:
                await ws.send_str("hello"); message=await ws.receive(timeout=5); assert message.data=="echo:hello"
        async with ClientSession(cookie_jar=CookieJar(unsafe=True)) as client:
            async with client.post(base+"/__auth_login",data={"username":"comfy","password":"secret-value"},allow_redirects=False) as response:
                cookie=response.headers.get("Set-Cookie",""); assert response.status==302; assert "comfy_session=session-value" in cookie; assert "HttpOnly" in cookie; assert "Secure" in cookie; assert "SameSite=Lax" in cookie
    finally:
        await proxy_runner.cleanup(); await upstream_runner.cleanup()

def test_compressed_http_websocket_and_cookie(monkeypatch): asyncio.run(scenario(monkeypatch))
