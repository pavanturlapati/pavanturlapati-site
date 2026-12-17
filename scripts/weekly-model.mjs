const MODEL = process.env.WEEKLY_MODEL ?? "claude-sonnet-5-5";
// USD per million tokens, from the Anthropic pricing page. Used only to print an estimate.
const PRICE_IN = 2;
const PRICE_OUT = 10;

const GITHUB_AUDIENCE = "https://api.anthropic.com";

const hasFederation = () =>
  Boolean(
    process.env.ANTHROPIC_FEDERATION_RULE_ID &&
      process.env.ANTHROPIC_ORGANIZATION_ID &&
      process.env.ANTHROPIC_SERVICE_ACCOUNT_ID &&
      process.env.ACTIONS_ID_TOKEN_REQUEST_URL &&
      process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN,
  );

// Returns the auth headers for one API call. An API key (local runs) wins if
// set. Otherwise swap a fresh GitHub OIDC token for a short-lived Anthropic
// token. GitHub tokens carry a jti, so each exchange needs a new one.
async function authHeaders() {
  if (process.env.ANTHROPIC_API_KEY) return { "x-api-key": process.env.ANTHROPIC_API_KEY };
  if (!hasFederation()) {
    throw new Error(
      "No credentials. Set ANTHROPIC_API_KEY (local), or run in GitHub Actions with id-token: write and the ANTHROPIC_FEDERATION_* variables.",
    );
  }
  const env = process.env;
  const jwtRes = await fetch(
    `${env.ACTIONS_ID_TOKEN_REQUEST_URL}&audience=${encodeURIComponent(GITHUB_AUDIENCE)}`,
    { headers: { Authorization: `Bearer ${env.ACTIONS_ID_TOKEN_REQUEST_TOKEN}` } },
  );
  if (!jwtRes.ok) throw new Error(`Could not get a GitHub OIDC token (HTTP ${jwtRes.status}).`);
  const { value: assertion } = await jwtRes.json();

  const exchange = {
    grant_type: "urn:ietf:params:oauth:grant-type:jwt-bearer",
    assertion,
    federation_rule_id: env.ANTHROPIC_FEDERATION_RULE_ID,
    organization_id: env.ANTHROPIC_ORGANIZATION_ID,
    service_account_id: env.ANTHROPIC_SERVICE_ACCOUNT_ID,
  };
  if (env.ANTHROPIC_WORKSPACE_ID) exchange.workspace_id = env.ANTHROPIC_WORKSPACE_ID;
  const res = await fetch("https://api.anthropic.com/v1/oauth/token", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(exchange),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    // Claims are not secret (they describe the workflow run). The token itself is never printed.
    const claims = JSON.parse(Buffer.from(assertion.split(".")[1], "base64url").toString());
    console.error(
      "GitHub token claims:",
      JSON.stringify(
        Object.fromEntries(
          ["iss", "sub", "aud", "ref", "repository", "repository_owner", "repository_owner_id", "event_name", "job_workflow_ref"].map((k) => [k, claims[k]]),
        ),
      ),
    );
    throw new Error(
      `Anthropic token exchange failed (HTTP ${res.status}). The reason is on the Authentication history page in the Claude Console (Settings > Workload identity).`,
    );
  }
  return { authorization: `Bearer ${data.access_token}` };
}

export async function callClaude({ system, user, schema, effort, maxTokens }) {
  const body = {
    model: MODEL,
    max_tokens: maxTokens,
    system,
    messages: [{ role: "user", content: user }],
    output_config: { effort, format: { type: "json_schema", schema } },
  };
  const res = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: {
      "content-type": "application/json",
      ...(await authHeaders()),
      "anthropic-version": "2023-06-01",
    },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(300_000),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(`Anthropic API ${res.status}: ${JSON.stringify(data.error ?? data)}`);
  if (data.stop_reason === "max_tokens") throw new Error("Model output was cut off (max_tokens).");
  if (data.stop_reason === "refusal") throw new Error("Model refused the request.");
  const text = data.content
    .filter((b) => b.type === "text")
    .map((b) => b.text)
    .join("");
  return { json: JSON.parse(text), usage: data.usage };
}

export const cost = (u) => (u.input_tokens * PRICE_IN + u.output_tokens * PRICE_OUT) / 1_000_000;
