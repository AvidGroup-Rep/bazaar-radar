import test from "node:test";
import assert from "node:assert/strict";
import {createServer} from "node:http";
import {spawn} from "node:child_process";
import {once} from "node:events";
import {createInterface} from "node:readline";

test("forward fragmented SSE before HTTP EOF", {timeout: 6000}, async t => {
  const server = createServer((req, res) => {
    req.resume();
    res.writeHead(200, {"content-type": "text/event-stream"});
    res.write(': keepalive\r\n\r\ndata: {"jsonrpc":"2.0",\r');
    setTimeout(() => res.write('\ndata: "id":0,"result":{"ok":true}}\r\n\r\n'), 20);
  });
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  const child = spawn(process.execPath, ["dist/index.js"], {
    env: {...process.env, BAZAAR_RADAR_MCP_URL: "http://127.0.0.1:"+server.address().port,
      BAZAAR_RADAR_MCP_TIMEOUT_MS: "1000"}
  });
  t.after(() => { child.kill(); server.close(); server.closeAllConnections(); });
  const lines = createInterface({input: child.stdout});
  child.stdin.write('{"jsonrpc":"2.0","id":0,"method":"ping"}\n');
  const [line] = await once(lines, "line");
  assert.deepEqual(JSON.parse(line), {jsonrpc:"2.0", id:0, result:{ok:true}});
});
