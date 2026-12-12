#!/usr/bin/env node
/**
 * Bazaar Radar @modelcontextprotocol/server v2 stdio-to-Streamable-HTTP bridge.
 *
 * Uses StdioServerTransport from `@modelcontextprotocol/server/stdio` for spec-compliant
 * stdio JSON-RPC framing, and relays messages to Bazaar Radar's Streamable HTTP `/mcp/`
 * endpoint, decoding both `application/json` and `text/event-stream` (SSE) responses.
 */

import { createInterface } from "node:readline";
import { Readable } from "node:stream";
import {
  isJSONRPCRequest,
  parseJSONRPCMessage,
  type JSONRPCErrorResponse,
  type JSONRPCMessage,
} from "@modelcontextprotocol/server";
import { StdioServerTransport } from "@modelcontextprotocol/server/stdio";

const DEFAULT_MCP_URL = "http://127.0.0.1:8088/mcp/";
const MCP_ENDPOINT = process.env.BAZAAR_RADAR_MCP_URL ?? DEFAULT_MCP_URL;
const REQUEST_TIMEOUT_MS = Number(process.env.BAZAAR_RADAR_MCP_TIMEOUT_MS ?? "30000");

let sessionId: string | undefined;

async function emitParsedPayload(
  transport: StdioServerTransport,
  rawJson: string,
  request: JSONRPCMessage,
): Promise<boolean> {
  let answered = false;
  const parsed: unknown = JSON.parse(rawJson);
  const items = Array.isArray(parsed) ? parsed : [parsed];
  for (const item of items) {
    const msg = parseJSONRPCMessage(item);
    await transport.send(msg);
    if (isJSONRPCRequest(request) && !("method" in msg) && msg.id === request.id) {
      answered = true;
    }
  }
  return answered;
}

async function sendRpcError(
  transport: StdioServerTransport,
  inbound: JSONRPCMessage,
  code: number,
  message: string,
): Promise<void> {
  if (!isJSONRPCRequest(inbound)) {
    return;
  }
  const errorResponse: JSONRPCErrorResponse = {
    jsonrpc: "2.0",
    id: inbound.id,
    error: { code, message },
  };
  await transport.send(errorResponse);
}

async function forwardToHttp(
  transport: StdioServerTransport,
  message: JSONRPCMessage,
): Promise<void> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  try {
    const headers: Record<string, string> = {
      "content-type": "application/json",
      accept: "application/json, text/event-stream",
    };
    if (sessionId) {
      headers["mcp-session-id"] = sessionId;
    }

    const response = await fetch(MCP_ENDPOINT, {
      method: "POST",
      headers,
      body: JSON.stringify(message),
      signal: controller.signal,
    });

    const returnedSession = response.headers.get("mcp-session-id");
    if (returnedSession) {
      sessionId = returnedSession;
    }

    if (!response.ok) {
      const detail = await response.text();
      throw new Error(`HTTP ${response.status}: ${detail.slice(0, 300)}`);
    }

    const contentType = response.headers.get("content-type")?.toLowerCase();
    if (contentType?.includes("text/event-stream") && response.body) {
      const stream = Readable.fromWeb(response.body);
      const lines = createInterface({ input: stream, crlfDelay: Infinity });
      let data: string[] = [];
      try {
        for await (const line of lines) {
          if (line === "data" || line.startsWith("data:")) {
            data.push(line.slice(5).replace(/^ /, ""));
          } else if (!line && data.length) {
            const payload = data.join("\n").trim();
            data = [];
            if (payload && await emitParsedPayload(transport, payload, message)) return;
          }
        }
      } finally {
        lines.close();
        stream.destroy();
      }
    } else {
      const payload = await response.text();
      if (payload.trim() && await emitParsedPayload(transport, payload, message)) return;
    }
    if (isJSONRPCRequest(message)) {
      throw new Error("Missing JSON-RPC response");
    }
  } catch (err) {
    const detail = err instanceof Error ? err.message : String(err);
    await sendRpcError(
      transport,
      message,
      -32000,
      `Bazaar Radar MCP bridge upstream error at ${MCP_ENDPOINT}: ${detail}`,
    );
  } finally {
    clearTimeout(timer);
  }
}

async function main(): Promise<void> {
  const transport = new StdioServerTransport();
  transport.onmessage = (message: JSONRPCMessage) => {
    void forwardToHttp(transport, message);
  };
  transport.onerror = (error: Error) => {
    process.stderr.write(`[bazaar-radar-mcp] transport error: ${error.message}\n`);
  };
  await transport.start();
}

void main();
