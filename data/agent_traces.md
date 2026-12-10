### Docs only
**User:** My embedded web app inside Discord gets blocked by the browser's Content Security Policy whenever it tries to fetch data from my external backend API. Why is this happening and how do I fix it?

- tool: `search_discord_docs`, arguments: `{"query": "Content Security Policy CSP fetch external backend API"}`

**Agent** (gemini-3.5-flash-lite):

This happens because Discord Activities run in a sandboxed environment protected by a Content Security Policy (CSP). To protect user privacy and block requests to malicious endpoints, the browser prevents your app from making direct network requests to external URLs. Instead, requests must go through Discord's proxy.

### How to Fix It

To allow your embedded app to communicate with your external backend API, you need to configure **URL Mappings** in the Discord Developer Portal:

1. Go to the [Discord Developer Portal](https://discord.com/developers/applications).
2. Select your application and navigate to **Activities** -> **URL Mappings**.
3. Create a new URL mapping by defining a **PREFIX** and a **TARGET**:
   * **PREFIX:** The relative path you will fetch from inside your app (e.g., `/api`).
   * **TARGET:** Your external backend domain **without the protocol** (e.g., `some-api.com` instead of `https://some-api.com`).

#### Formatting Rules & Tips:
* **No Protocols in Targets:** Do not include `https://`, `wss://`, etc., in the target field.
* **Parameter Matching:** You can use parameter matching if your external domain has dynamic subdomains (e.g., Prefix: `/google/{subdomain}` -> Target: `{subdomain}.google.com`).
* **Path Ordering:** If you have multiple prefixes with overlapping initial paths, place the longer/more specific path *before* the shorter one (e.g., put `/foo/bar` before `/foo`).
* **Third-Party Libraries:** If a third-party npm module or library is making the requests to external URLs and triggering CSP errors, you can use the Embedded App SDK's `patchUrlMappings` function when initializing your app:

```javascript
import { patchUrlMappings } from '@discord/embedded-app-sdk';

const isProd = process.env.NODE_ENV === 'production';

async function setupApp() {
  if (isProd) {
    patchUrlMappings([{ prefix: '/foo', target: 'foo.com' }]);
  }
  // Continue app initialization...
}
```

Once configured, you can make requests to your relative prefix path (e.g., fetch(`/api/data`)), and Discord's proxy will safely forward them to your external backend.

Source: [Discord Developer Documentation - Local Development & URL Mapping](https://docs.discord.com/developers/activities/development-guides/local-development#url-mapping)

### Docs only
**User:** What is the Gateway Close Event code for Invalid Shard, and can you reconnect?

- tool: `search_discord_docs`, arguments: `{"query": "gateway close event code invalid shard reconnect"}`
- tool: `search_discord_docs`, arguments: `{"query": "gateway close event codes 4010 invalid shard"}`

**Agent** (gemini-3.5-flash-lite):

The documentation and tutorials for Discord Activities and the Embedded App SDK do not cover Gateway Close Event codes or shard reconnect details.

### Time only
**User:** What's today's date?

- tool: `get_time`, arguments: `{"timezone": "Africa/Cairo"}`

**Agent** (gemini-3.5-flash-lite):

Today's date is Thursday, 10 December 2026.

### Both tools, turn 1
**User:** What are Linked Roles in Discord?

- tool: `search_discord_docs`, arguments: `{"query": "Linked Roles overview what are they"}`

**Agent** (gemini-3.5-flash-lite):

**Linked Roles** are a type of role in Discord that require users to connect to a 3rd-party service and meet specific, defined criteria in order to receive or keep the role. 

Key aspects of linked roles include:
* **Custom Criteria:** While a role's requirement can simply be connecting to a third-party service, it can also be configured much more narrowly—such as having a verified account, reaching certain stats, or having a minimum number of followers.
* **App Metadata:** Apps can define their own role connection metadata, which server administrators use to configure linked roles in servers where the app is installed.
* **OAuth2 Integration:** Apps must set up an OAuth2 flow to allow users to authenticate and grant the required `role_connections.write` scope.

Source: [Configuring App Metadata for Linked Roles](https://docs.discord.com/developers/tutorials/configuring-app-metadata-for-linked-roles)

### Both tools, turn 2
**User:** Give me the .env variables needed for that tutorial, with a comment header containing today's date.

- tool: `get_time`, arguments: `{"timezone": "Africa/Cairo"}`

**Agent** (gemini-3.5-flash-lite):

```env
# Date: Thursday, December 10, 2026
DISCORD_CLIENT_ID=<your OAuth2 client Id>
DISCORD_CLIENT_SECRET=<your OAuth2 client secret>
DISCORD_TOKEN=<your bot token>
DISCORD_REDIRECT_URI=https://<your-project-name>.glitch.me/discord-oauth-callback
COOKIE_SECRET=<random generated UUID>
```

Source: [Configuring App Metadata for Linked Roles](https://docs.discord.com/developers/tutorials/configuring-app-metadata-for-linked-roles#running-your-app)

### No tool
**User:** Hi, what can you help me with?

- no tool called

**Agent** (gemini-3.5-flash-lite):

I can help you build Discord Activities and follow the official Discord developer tutorials! 

Specifically, I can answer questions and provide information about:
- **Discord Activities**: Building embedded apps, using the Embedded App SDK, local development, networking and the Discord proxy, URL mappings, Content Security Policy (CSP), multiplayer mechanics, mobile support, layout design, and assets.
- **Official Tutorials**: Linked roles, user-installable apps, hosting on Cloudflare Workers, and community invites.
- **Discord Status**: Checking live service status for Discord (API, gateway, voice, Activities, etc.).

Feel free to ask a question or let me know what you're working on!

### Bonus: image
**User:** Show me what the URL Mappings settings look like in the Developer Portal.

- tool: `search_discord_docs`, arguments: `{"query": "URL Mappings Developer Portal"}`

**Agent** (gemini-3.5-flash-lite):

To add or modify your application's URL mappings, navigate to your app's settings in the Developer Portal under **Activities > URL Mappings** (or go directly via [Discord Developer Portal - URL Mappings](https://discord.com/developers/applications/select/embedded/url-mappings)).

Here is what configuring your URL mappings looks like in the Developer Portal:

![Configuring your URL Mapping](https://raw.githubusercontent.com/discord/discord-api-docs/main/images/activities/url-mapping-tutorial.png)

### Formatting Rules & Example
* **Prefix / Target Formatting:** URL targets should not include protocols like `https://` or `wss://` (omit the protocol and use only the domain/path target).
* **Example for local development (using a tool like `cloudflared`):**
  | PREFIX | TARGET |
  |---|---|
  | `/` | `your-tunnel-subdomain.trycloudflare.com` |
* **Example for API proxying:**
  | PREFIX | TARGET |
  |---|---|
  | `/api` | `some-api.com` |

Sources:
- [Building Your First Activity in Discord > Step 4: Running your app in Discord > Set up your Activity URL Mapping](https://docs.discord.com/developers/activities/building-an-activity#set-up-your-activity-url-mapping)
- [Local Development > Run Your Application Locally > URL Mapping](https://docs.discord.com/developers/activities/development-guides/local-development#url-mapping)

### Bonus: live status
**User:** Is Discord having any problems right now?

- tool: `get_discord_status`, arguments: `{}`

**Agent** (gemini-3.5-flash-lite):

Discord is currently fully operational. All 32 monitored components are working normally with no active incidents or problems reported. 

You can check live updates directly at [discordstatus.com](https://discordstatus.com).
