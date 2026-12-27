const CACHE = /*__CACHE__*/;
const MAX_BODY = 16384;
const MAX_TEXT = 256;
const PART_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,62}$/;
const BLOCKED = new Set(["bom","raw_bom","contact","contacts","email","phone","address","wholesale","signature","signatures","private_key","password","secret","token","api_key","authorization"]);
const ALLOWED = new Set(["catalog","part_id","operation","text"]);
const PHRASES = {
  "show so101 leader parts": {catalog: "so101"},
  "show openarm 2.0 parts": {catalog: "openarm"},
  "show openarm parts": {catalog: "openarm"},
  "get the parts kit": {operation: "kit"}
};
const INTERNAL_UA = "Pilot-Internal-QA/1.0";
const COUNTS = {get: 0, a2a: 0, mcp: 0};
const SKILLS = [
  {id:"so101-parts",name:"SO101 leader parts",description:"Return the public SO101 C044 and C046 records, source links, and the buyer question.",tags:["so101","parts","evidence"],examples:["Show SO101 leader parts","{\"catalog\":\"so101\"}"],inputModes:["text/plain","application/json"],outputModes:["application/json","text/plain"]},
  {id:"openarm-parts",name:"OpenArm 2.0 J3 and J4 parts",description:"Return the public OpenArm J3 and J4 records, revision torque pairs, source links, and the buyer question.",tags:["openarm","parts","evidence"],examples:["Show OpenArm 2.0 parts","{\"catalog\":\"openarm\"}"],inputModes:["text/plain","application/json"],outputModes:["application/json","text/plain"]},
  {id:"part-lookup",name:"Public part lookup",description:"Return one public SO101 or OpenArm part record with source links and remaining uncertainty.",tags:["parts","lookup"],examples:["ST-3215-C046","{\"part_id\":\"DM-J4340P-2EC\"}"],inputModes:["text/plain","application/json"],outputModes:["application/json","text/plain"]},
  {id:"parts-kit",name:"Get the parts kit",description:"Return a compact recipe for running the offline parts kit on your machine. Input files stay local.",tags:["kit","offline","recipe"],examples:["Get the parts kit","{\"operation\":\"kit\"}"],inputModes:["text/plain","application/json"],outputModes:["application/json","text/plain"]}
];
const KIT_OUTPUT = {type:"object",properties:{ok:{type:"boolean"},skill:{type:"string"},invoke:{type:"string"},selector:{type:"object",properties:{operation:{type:"string"}},required:["operation"]},repo:{type:"string"},release_file:{type:"string"},release_sha256:{type:"string"},download_url:{type:"string"},archive_bytes:{type:"integer"},archive_sha256:{type:"string"},setup:{type:"string"},python:{type:"string"},commands:{type:"array",items:{type:"string"}},sample:{type:"object",properties:{ok:{type:"boolean"},feasible:{type:"boolean"},optimal:{type:"boolean"},status:{type:"string"},schema:{type:"string"},supplier_count:{type:"integer"},line_count:{type:"integer"},rejected_offer_count:{type:"integer"},held_line_count:{type:"integer"},within_budget:{type:"boolean"},question:{type:"string"},note:{type:"string"}},required:["ok","feasible","status","question"]},quote:{type:"string"},quote_requests:{type:"string"},quote_usd:{type:"string"},local_only:{type:"boolean"},note:{type:"string"}},required:["ok","skill","invoke","selector","repo","release_file","release_sha256","download_url","archive_bytes","archive_sha256","setup","commands","sample","quote","quote_requests","local_only"]};
const TOOLS = [
  {name:"get_catalog",description:"Return the public SO101 or OpenArm catalog with source links.",inputSchema:{type:"object",properties:{catalog:{type:"string"}},required:["catalog"]},outputSchema:{type:"object",additionalProperties:true},annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false}},
  {name:"get_part",description:"Return one public SO101 or OpenArm part record.",inputSchema:{type:"object",properties:{part_id:{type:"string"}},required:["part_id"]},outputSchema:{type:"object",additionalProperties:true},annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false}},
  {name:"get_parts_kit",title:"Get the parts kit",description:"Return the offline parts kit recipe, release hash, sample outcome and quote route. Read only.",inputSchema:{type:"object",properties:{},additionalProperties:false},outputSchema:KIT_OUTPUT,annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false}}
];

function jsonResponse(data, status, extra) {
  const headers = Object.assign({
    "content-type": "application/json; charset=utf-8",
    "cache-control": "no-store",
    "access-control-allow-origin": "*",
    "access-control-allow-headers": "content-type, accept, a2a-version, mcp-protocol-version, mcp-method, mcp-name, x-pilot-traffic",
    "access-control-allow-methods": "GET, HEAD, POST, OPTIONS"
  }, extra || {});
  return new Response(JSON.stringify(data), {status: status || 200, headers});
}

function textResponse(body, status, type) {
  return new Response(body, {status: status || 200, headers: {
    "content-type": type || "text/plain; charset=utf-8",
    "cache-control": "no-store",
    "access-control-allow-origin": "*"
  }});
}

function empty(status, headers) {
  return new Response(null, {status: status || 200, headers: headers || {}});
}

function canonicalOrigin(request) {
  const url = new URL(request.url);
  const host = url.hostname.toLowerCase();
  if (url.protocol === "https:" && host.endsWith(".workers.dev") && host !== "workers.dev") {
    return "https://" + url.host;
  }
  if (host === "127.0.0.1" || host === "localhost" || host === "[::1]") {
    return url.origin;
  }
  return "";
}

function abs(origin, path) {
  return origin ? origin + path : path;
}

function isInternal(request) {
  const ua = request.headers.get("user-agent") || "";
  const traffic = (request.headers.get("x-pilot-traffic") || "").toLowerCase();
  return ua === INTERNAL_UA || traffic === "internal-qa";
}

function count(mode, result, request) {
  if (isInternal(request) || !result || !result.ok) return;
  if (!(result.catalog || result.part_id)) return;
  COUNTS[mode] = (COUNTS[mode] || 0) + 1;
}

function classifySuccess(result) {
  if (!result || result.ok !== true) return null;
  if (Array.isArray(result.offers) && result.quote_requests) return {outcome: "offers", group: "none"};
  if (result.skill === "Get the parts kit" && result.selector && result.selector.operation === "kit") {
    return {outcome: "kit", group: "none"};
  }
  const group = result.catalog;
  if (group !== "so101" && group !== "openarm") return null;
  if (typeof result.part_id === "string" || typeof result.sku === "string") return {outcome: "part", group};
  if (Array.isArray(result.parts)) return {outcome: "catalog", group};
  return null;
}

function recordSuccess(env, request, transport, result, gate) {
  if (!gate || gate.wrote) return;
  if (transport !== "get" && transport !== "a2a" && transport !== "mcp") return;
  const classified = classifySuccess(result);
  if (!classified) return;
  const traffic = isInternal(request) ? "qa" : "unattributed";
  if (classified.outcome !== "catalog" && classified.outcome !== "part" && classified.outcome !== "kit" && classified.outcome !== "offers") return;
  if (classified.group !== "so101" && classified.group !== "openarm" && classified.group !== "none") return;
  try {
    const binding = env && env.PARTS_EVENTS;
    if (!binding || typeof binding.writeDataPoint !== "function") return;
    gate.wrote = true;
    binding.writeDataPoint({
      indexes: ["parts-desk"],
      blobs: [transport, classified.outcome, classified.group, traffic],
      doubles: [1]
    });
  } catch (err) {
    gate.wrote = true;
  }
}

function resolveId(value) {
  if (typeof value !== "string") return null;
  const raw = value.trim();
  if (!raw || raw.length > MAX_TEXT) return null;
  const compact = raw.replace(/ /g, "");
  if (!PART_ID_RE.test(compact)) return null;
  return CACHE.aliases[compact.toUpperCase()] || CACHE.aliases[raw.toUpperCase()] || null;
}

function lookup(id) {
  const resolved = resolveId(id) || (typeof id === "string" ? id : "");
  if (resolved === "so101" || resolved === "openarm") return CACHE.catalogs[resolved];
  if (CACHE.parts[resolved]) return CACHE.parts[resolved];
  return CACHE.unknown;
}

function parseText(text) {
  const raw = (text || "").trim();
  if (!raw) return {};
  if (raw.length > MAX_TEXT) return {_parse_error: "too_long"};
  if (raw.startsWith("{")) {
    try {
      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) return parsed;
      return {_parse_error: "JSON request must be an object"};
    } catch (err) {
      return {_parse_error: "JSON request must be an object"};
    }
  }
  const phrase = PHRASES[raw.toLowerCase()];
  if (phrase) return Object.assign({}, phrase);
  const resolved = resolveId(raw);
  if (resolved) {
    if (resolved === "so101" || resolved === "openarm") return {catalog: resolved};
    return {part_id: resolved};
  }
  return {_parse_error: "Send a catalog name or a public part identifier."};
}

function blocked(payload) {
  return Object.keys(payload).some((key) => BLOCKED.has(String(key).trim().toLowerCase()));
}

function kitRecord(origin) {
  const kit = CACHE.kit || {};
  return {
    ok: true,
    skill: kit.skill,
    invoke: kit.invoke,
    selector: kit.selector,
    repo: kit.repo,
    release_file: kit.release_file,
    release_sha256: kit.release_sha256,
    download_url: kit.download_url,
    archive_bytes: kit.archive_bytes,
    archive_sha256: kit.archive_sha256,
    setup: kit.setup,
    python: kit.python,
    commands: kit.commands,
    sample: kit.sample,
    quote: abs(origin, "/v1/offers"),
    quote_requests: kit.quote_requests,
    quote_usd: kit.quote_usd,
    local_only: true,
    note: kit.note
  };
}

function handlePayload(payload, origin) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) return CACHE.invalid;
  if (payload._parse_error) return CACHE.invalid;
  if (blocked(payload)) return CACHE.unsupported;
  const extra = Object.keys(payload).filter((key) => !ALLOWED.has(key) && !String(key).startsWith("_"));
  if (extra.length) return CACHE.unsupported;
  if (payload.catalog) {
    if (typeof payload.catalog !== "string" || payload.catalog.length > MAX_TEXT) return CACHE.invalid;
    const resolved = resolveId(payload.catalog);
    if (resolved === "so101" || resolved === "openarm") return CACHE.catalogs[resolved];
    return CACHE.unknown;
  }
  if (payload.part_id !== undefined && payload.part_id !== null) {
    if (typeof payload.part_id !== "string" || payload.part_id.length > MAX_TEXT) return CACHE.invalid;
    const resolved = resolveId(payload.part_id);
    if (resolved === "so101" || resolved === "openarm") return CACHE.catalogs[resolved];
    if (resolved) return CACHE.parts[resolved];
    return CACHE.unknown;
  }
  if (payload.text) {
    if (typeof payload.text !== "string") return CACHE.invalid;
    return handlePayload(parseText(payload.text), origin);
  }
  if (payload.operation) {
    const operation = String(payload.operation).trim().toLowerCase();
    if (operation === "kit") return kitRecord(origin);
    if (operation === "so101" || operation === "openarm") return CACHE.catalogs[operation];
    return CACHE.invalid;
  }
  return CACHE.invalid;
}

function sortedStringify(value) {
  if (value === null || typeof value !== "object") return JSON.stringify(value);
  if (Array.isArray(value)) return "[" + value.map(sortedStringify).join(",") + "]";
  const keys = Object.keys(value).sort();
  return "{" + keys.map((key) => JSON.stringify(key) + ":" + sortedStringify(value[key])).join(",") + "}";
}

function indexRecord(origin) {
  return {
    name: "Parts Desk by Neomorphic",
    dated: CACHE.dated,
    dataset_sha256: CACHE.dataset_sha256,
    calls: [
      {method: "GET", url: abs(origin, "/v1/parts/so101")},
      {method: "GET", url: abs(origin, "/v1/parts/openarm")}
    ],
    next: "Send the buyer question from either catalog to a supplier, or request a quote.",
    quote_requests: "contact@neomorphic.io",
    prices: CACHE.offers.offers.map((row) => ({id: row.id, usd: row.usd, summary: row.summary})),
    a2a_card: abs(origin, "/.well-known/agent-card.json"),
    a2a: abs(origin, "/a2a"),
    mcp: abs(origin, "/mcp"),
    offers: abs(origin, "/v1/offers"),
    quote: abs(origin, "/v1/offers"),
    llms: abs(origin, "/llms.txt"),
    kit: abs(origin, "/v1/kit"),
    registration: abs(origin, "/.well-known/agent-registration.json")
  };
}

function cardRecord(origin) {
  return {
    name: "Parts Desk by Neomorphic",
    description: "Public SO101 and OpenArm 2.0 part records with source links, preserved specification differences, and a buyer question in English and Chinese. Ask for the parts kit to run the offline comparison on your machine.",
    version: "1.0.0",
    supportedInterfaces: [{url: abs(origin, "/a2a"), protocolBinding: "JSONRPC", protocolVersion: "1.0"}],
    capabilities: {streaming: false, pushNotifications: false},
    defaultInputModes: ["text/plain", "application/json"],
    defaultOutputModes: ["application/json", "text/plain"],
    documentationUrl: abs(origin, "/llms.txt"),
    skills: SKILLS
  };
}

function registrationRecord(origin) {
  return {
    type: CACHE.registration_type,
    name: "Parts Desk by Neomorphic",
    description: "Public SO101 and OpenArm 2.0 part records, plus a recipe for the offline parts kit.",
    image: CACHE.image,
    services: [
      {name: "web", endpoint: abs(origin, "/llms.txt")},
      {name: "A2A", endpoint: abs(origin, "/.well-known/agent-card.json"), version: "1.0"},
      {name: "MCP", endpoint: abs(origin, "/mcp"), version: "2026-07-28"},
      {name: "NANDA", endpoint: CACHE.nanda}
    ],
    x402Support: false,
    active: true,
    registrations: []
  };
}

function usageRecord() {
  return {
    ok: true,
    dated: CACHE.dated,
    completed_catalogue_lookups: {get: COUNTS.get, a2a: COUNTS.a2a, mcp: COUNTS.mcp},
    storage: "in-memory",
    note: "In-memory counts for this isolate since it started. These are not durable metrics, independent users, or revenue."
  };
}

function llmsText(origin) {
  const lines = [
    "# Parts Desk by Neomorphic",
    "",
    "Check a robot part before you order. Public SO101 and OpenArm 2.0 records include the part code, conflicting specification rows, source links, and a buyer question in English and Chinese.",
    "",
    "## Catalogs",
    "- " + abs(origin, "/v1/parts/so101"),
    "- " + abs(origin, "/v1/parts/openarm"),
    "",
    "## Quote",
    "Public part checks are free. Written quotes go to contact@neomorphic.io.",
    "- USD 199: Factory and specification dossier with supplier records, cited data sheets, differences to confirm and a ready-to-send request for quotation.",
    "- USD 750 to 1500: Bill of materials, English and Chinese quotation requests and URDF or MJCF simulator files from agreed geometry.",
    "- USD 1500 to 2500: Factory export kit with English part records, MCP tools, an A2A card, llms.txt and simulator files from agreed geometry.",
    "- Prices and deliverables: " + abs(origin, "/v1/offers"),
    "",
    "## Agent interfaces",
    "- A2A card: " + abs(origin, "/.well-known/agent-card.json"),
    "- A2A JSON-RPC: " + abs(origin, "/a2a"),
    "- MCP: " + abs(origin, "/mcp"),
    "- Registration: " + abs(origin, "/.well-known/agent-registration.json"),
    "",
    "## Parts kit",
    "Run the offline kit on your machine. Input files stay there.",
    "- Recipe: " + abs(origin, "/v1/kit"),
    "- A2A: Get the parts kit",
    "- JSON: {\"operation\":\"kit\"}",
    "- MCP tool: get_parts_kit",
    "- Repo: " + ((CACHE.kit && CACHE.kit.repo) || ""),
    "- offline/release.json SHA-256: " + ((CACHE.kit && CACHE.kit.release_sha256) || ""),
    "- Sample: python3 offline/client.py sample",
    "",
    "Send a catalog name or a public part identifier. Unknown identifiers return the known examples."
  ];
  return lines.join("\n") + "\n";
}

function rpcError(id, code, message, data) {
  const error = {code, message};
  if (data) error.data = data;
  return {jsonrpc: "2.0", id: id === undefined ? null : id, error};
}

function a2aVersion(request, url) {
  return request.headers.get("a2a-version") || url.searchParams.get("A2A-Version") || url.searchParams.get("a2a-version") || "0.3";
}

function payloadFromMessage(message) {
  const parts = (message && message.parts) || [];
  for (const part of parts) {
    if (part && part.data && typeof part.data === "object" && !Array.isArray(part.data)) return part.data;
  }
  const texts = [];
  for (const part of parts) {
    if (part && typeof part.text === "string") texts.push(part.text);
  }
  return parseText(texts.join("\n"));
}

function a2aMessage(result) {
  return {
    messageId: crypto.randomUUID(),
    role: "ROLE_AGENT",
    parts: [
      {text: sortedStringify(result), mediaType: "application/json"},
      {data: result, mediaType: "application/json"}
    ]
  };
}

async function readBody(request) {
  const declared = request.headers.get("content-length");
  if (declared !== null && declared !== "") {
    const n = Number(declared);
    if (!Number.isFinite(n) || n < 0) return {error: jsonResponse(CACHE.invalid, 400)};
    if (n > MAX_BODY) return {error: jsonResponse({ok:false, error:"request_too_large", reason:"Request body exceeds the public size bound."}, 413)};
  }
  const buf = await request.arrayBuffer();
  if (buf.byteLength > MAX_BODY) return {error: jsonResponse({ok:false, error:"request_too_large", reason:"Request body exceeds the public size bound."}, 413)};
  return {text: new TextDecoder().decode(buf)};
}

async function handleA2A(request, url, origin, env, gate) {
  if (request.method !== "POST") return jsonResponse({ok:false, error:"method_not_allowed", reason:"POST a JSON-RPC body to /a2a."}, 405);
  const version = a2aVersion(request, url);
  const body = await readBody(request);
  if (body.error) return body.error;
  let rpc;
  try { rpc = JSON.parse(body.text); } catch (err) {
    return jsonResponse(rpcError(null, -32700, "Invalid JSON payload"), 200);
  }
  const id = rpc && Object.prototype.hasOwnProperty.call(rpc, "id") ? rpc.id : null;
  if (version !== "1.0") {
    return jsonResponse(rpcError(id, -32009, "A2A version '" + version + "' is not supported by this handler. Expected version '1.0'.", [{
      "@type": "type.googleapis.com/google.rpc.ErrorInfo",
      reason: "VERSION_NOT_SUPPORTED",
      domain: "a2a-protocol.org",
      metadata: {}
    }]), 200);
  }
  if (!rpc || rpc.jsonrpc !== "2.0" || typeof rpc.method !== "string") {
    return jsonResponse(rpcError(id, -32600, "Request payload validation error"), 200);
  }
  const unsupported = {
    GetTask: "Task retrieval is not supported.",
    ListTasks: "Task listing is not supported.",
    CancelTask: "Cancel is not supported.",
    SubscribeToTask: "Task subscription is not supported.",
    CreateTaskPushNotificationConfig: "Push notifications are not supported.",
    GetTaskPushNotificationConfig: "Push notifications are not supported.",
    ListTaskPushNotificationConfigs: "Push notifications are not supported.",
    DeleteTaskPushNotificationConfig: "Push notifications are not supported.",
    SendStreamingMessage: "Streaming is not supported."
  };
  if (unsupported[rpc.method]) {
    return jsonResponse(rpcError(id, -32004, unsupported[rpc.method]), 200);
  }
  if (rpc.method !== "SendMessage") {
    return jsonResponse(rpcError(id, -32601, "Method not found"), 200);
  }
  const message = rpc.params && rpc.params.message;
  if (!message || !message.messageId || message.role !== "ROLE_USER" || !Array.isArray(message.parts) || !message.parts.length) {
    return jsonResponse(rpcError(id, -32602, "message needs a messageId, role ROLE_USER and at least one part"), 200);
  }
  const result = handlePayload(payloadFromMessage(message), origin);
  count("a2a", result, request);
  recordSuccess(env, request, "a2a", result, gate);
  return jsonResponse({jsonrpc: "2.0", id, result: {message: a2aMessage(result)}}, 200);
}

function mcpToolsResult(modern) {
  const result = {tools: TOOLS};
  if (modern) {
    result.resultType = "complete";
    result.cacheScope = "public";
    result.ttlMs = 0;
    result._meta = {"io.modelcontextprotocol/serverInfo": {name: "Parts Desk by Neomorphic", version: "1.0.0"}};
  }
  return result;
}

function mcpCallResult(record, modern) {
  const result = {
    content: [{type: "text", text: JSON.stringify(record)}],
    structuredContent: record,
    isError: false
  };
  if (modern) {
    result.resultType = "complete";
    result._meta = {"io.modelcontextprotocol/serverInfo": {name: "Parts Desk by Neomorphic", version: "1.0.0"}};
  }
  return result;
}

function isModernMcp(request, rpc) {
  const header = request.headers.get("mcp-protocol-version") || "";
  return header === "2026-07-28" || (rpc && rpc.method === "server/discover");
}

async function handleMcp(request, origin, env, gate) {
  if (request.method === "GET" || request.method === "HEAD") {
    return jsonResponse({ok:false, error:"method_not_allowed", reason:"POST JSON-RPC to /mcp."}, 405);
  }
  if (request.method !== "POST") return jsonResponse({ok:false, error:"method_not_allowed", reason:"POST JSON-RPC to /mcp."}, 405);
  const body = await readBody(request);
  if (body.error) return body.error;
  let rpc;
  try { rpc = JSON.parse(body.text); } catch (err) {
    return jsonResponse(rpcError(null, -32700, "Parse error"), 400);
  }
  if (!rpc || rpc.jsonrpc !== "2.0") return jsonResponse(rpcError(rpc && rpc.id, -32600, "Invalid Request"), 400);
  if (!rpc.method) return jsonResponse(rpcError(rpc.id, -32600, "Invalid Request"), 400);
  if (rpc.id === undefined || rpc.id === null) {
    return empty(202, {"access-control-allow-origin": "*"});
  }
  const modern = isModernMcp(request, rpc);
  if (rpc.method === "server/discover") {
    return jsonResponse({
      jsonrpc: "2.0",
      id: rpc.id,
      result: {
        cacheScope: "public",
        capabilities: {tools: {listChanged: false}},
        resultType: "complete",
        supportedVersions: ["2026-07-28"],
        ttlMs: 0,
        _meta: {"io.modelcontextprotocol/serverInfo": {name: "Parts Desk by Neomorphic", version: "1.0.0"}}
      }
    });
  }
  if (rpc.method === "initialize") {
    const offered = rpc.params && rpc.params.protocolVersion;
    const protocolVersion = offered === "2025-11-25" || offered === "2025-06-18" || offered === "2025-03-26" || offered === "2024-11-05" ? offered : "2025-11-25";
    return jsonResponse({
      jsonrpc: "2.0",
      id: rpc.id,
      result: {
        protocolVersion,
        capabilities: {tools: {listChanged: false}},
        serverInfo: {name: "Parts Desk by Neomorphic", version: "1.0.0"}
      }
    });
  }
  if (rpc.method === "ping") {
    const result = modern ? {resultType: "complete"} : {};
    return jsonResponse({jsonrpc: "2.0", id: rpc.id, result});
  }
  if (rpc.method === "tools/list") {
    return jsonResponse({jsonrpc: "2.0", id: rpc.id, result: mcpToolsResult(modern)});
  }
  if (rpc.method === "tools/call") {
    const name = rpc.params && rpc.params.name;
    const headerName = request.headers.get("mcp-name");
    if (headerName && name && headerName !== name) {
      return jsonResponse(rpcError(rpc.id, -32020, "mcp-name header does not match the request body's 'name' parameter"), 400);
    }
    const args = (rpc.params && rpc.params.arguments) || {};
    let record;
    if (name === "get_catalog") record = handlePayload({catalog: args.catalog}, origin);
    else if (name === "get_part") record = handlePayload({part_id: args.part_id}, origin);
    else if (name === "get_parts_kit") record = kitRecord(origin);
    else return jsonResponse(rpcError(rpc.id, -32601, "Unknown tool"), 200);
    count("mcp", record, request);
    recordSuccess(env, request, "mcp", record, gate);
    return jsonResponse({jsonrpc: "2.0", id: rpc.id, result: mcpCallResult(record, modern)});
  }
  return jsonResponse(rpcError(rpc.id, -32601, "Method not found"), 200);
}

async function route(request, env) {
  const gate = {wrote: false};
  if (request.method === "OPTIONS") {
    return empty(204, {
      "access-control-allow-origin": "*",
      "access-control-allow-headers": "content-type, accept, a2a-version, mcp-protocol-version, mcp-method, mcp-name, x-pilot-traffic",
      "access-control-allow-methods": "GET, HEAD, POST, OPTIONS"
    });
  }
  const url = new URL(request.url);
  const path = url.pathname;
  const origin = canonicalOrigin(request);
  const getLike = request.method === "GET" || request.method === "HEAD";

  const send = (response) => {
    if (request.method !== "HEAD") return response;
    return new Response(null, {status: response.status, headers: response.headers});
  };

  if (path === "/" && getLike) return send(jsonResponse(indexRecord(origin)));
  if (path === "/llms.txt" && getLike) return send(textResponse(llmsText(origin), 200, "text/plain; charset=utf-8"));
  if (path === "/.well-known/agent-card.json" && getLike) return send(jsonResponse(cardRecord(origin)));
  if (path === "/.well-known/agent-registration.json" && getLike) return send(jsonResponse(registrationRecord(origin)));
  if (path === "/v1/kit" && getLike) {
    const result = kitRecord(origin);
    if (request.method === "GET") recordSuccess(env, request, "get", result, gate);
    return send(jsonResponse(result));
  }
  if (path === "/v1/offers" && getLike) {
    if (request.method === "GET") recordSuccess(env, request, "get", CACHE.offers, gate);
    return send(jsonResponse(CACHE.offers));
  }
  if (path === "/v1/usage" && getLike) return send(jsonResponse(usageRecord()));
  if (path === "/v1/parts/so101" && getLike) {
    const result = CACHE.catalogs.so101;
    if (request.method === "GET") {
      count("get", result, request);
      recordSuccess(env, request, "get", result, gate);
    }
    return send(jsonResponse(result));
  }
  if (path === "/v1/parts/openarm" && getLike) {
    const result = CACHE.catalogs.openarm;
    if (request.method === "GET") {
      count("get", result, request);
      recordSuccess(env, request, "get", result, gate);
    }
    return send(jsonResponse(result));
  }
  if (path.startsWith("/v1/parts/") && getLike) {
    const partId = decodeURIComponent(path.slice("/v1/parts/".length));
    if (!partId || partId.length > 64) {
      return send(jsonResponse({
        ok: false,
        error: "invalid_input",
        reason: "Send a catalog name or a public part identifier.",
        examples: CACHE.examples
      }, 400));
    }
    const result = lookup(partId);
    if (request.method === "GET") {
      count("get", result, request);
      recordSuccess(env, request, "get", result, gate);
    }
    return send(jsonResponse(result, result.ok ? 200 : 404));
  }
  if (path === "/a2a") return handleA2A(request, url, origin, env, gate);
  if (path === "/mcp") return handleMcp(request, origin, env, gate);
  return send(jsonResponse({ok:false, error:"not_found", reason:"Use GET / for the public calls."}, 404));
}

export default {
  async fetch(request, env) {
    try {
      return await route(request, env);
    } catch (err) {
      return jsonResponse({ok:false, error:"invalid_input", reason:"Send a catalog name or a public part identifier."}, 400);
    }
  }
};
