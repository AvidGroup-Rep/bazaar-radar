#!/usr/bin/env node
/**
 * Bazaar Radar @modelcontextprotocol/server v2 stdio-to-Streamable-HTTP bridge.
 *
 * Uses StdioServerTransport from `@modelcontextprotocol/server/stdio` for spec-compliant
 * stdio JSON-RPC framing, and relays messages to Bazaar Radar's Streamable HTTP `/mcp/`
 * endpoint, decoding both `application/json` and `text/event-stream` (SSE) responses.
 */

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

function extractSsePayloads(sseBody: string): string[] {
  const payloads: string[] = [];
  const normalized = sseBody.replace(/\r\n/g, "\n");
  for (const eventBlock of normalized.split("\n\n")) {
    const dataLines: string[] = [];
    for (const rawLine of eventBlock.split("\n")) {
      if (rawLine.startsWith("data:")) {
        dataLines.push(rawLine.slice(5).trimStart());
      }
    }
    const joined = dataLines.join("\n").trim();
    if (joined) {
      payloads.push(joined);
    }
  }
  return payloads;
}

async function emitParsedPayload(
  transport: StdioServerTransport,
  rawJson: string,
): Promise<void> {
  const parsed: unknown = JSON.parse(rawJson);
  const items = Array.isArray(parsed) ? parsed : [parsed];
  for (const item of items) {
    const msg = parseJSONRPCMessage(item);
    await transport.send(msg);
  }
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

    if (response.status === 202 || response.status === 204) {
      return;
    }

    const bodyText = await response.text();
    if (!response.ok) {
      await sendRpcError(
        transport,
        message,
        -32000,
        `Upstream HTTP ${response.status} from ${MCP_ENDPOINT}: ${bodyText.slice(0, 300)}`,
      );
      return;
    }

    if (!bodyText.trim()) {
      return;
    }

    const contentType = (response.headers.get("content-type") ?? "").toLowerCase();
    if (contentType.includes("text/event-stream")) {
      for (const payload of extractSsePayloads(bodyText)) {
        await emitParsedPayload(transport, payload);
      }
      return;
    }

    await emitParsedPayload(transport, bodyText);
  } catch (err) {
    const detail = err instanceof Error ? err.message : String(err);
    await sendRpcError(
      transport,
      message,
      -32000,
      `Bazaar Radar MCP bridge failed to reach ${MCP_ENDPOINT}: ${detail}`,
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
