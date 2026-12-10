### Docs only (CSP)
**Question:** My embedded web app inside Discord gets blocked by the browser's Content Security Policy whenever it tries to fetch data from my external backend API. Why is this happening and how do I fix it?

| rank | similarity | page | section | chunks | subsections |
|---|---|---|---|---|---|
| 1 | 0.775 | building-an-activity.mdx | Step 5: Authorizing & authenticating users > Calling external resources from your activity | 1 | 0 |
| 2 | 0.763 | local-development.mdx | Run Your Application Locally > URL Mapping | 4 | 0 |
| 3 | 0.752 | networking.mdx | Security Considerations | 1 | 0 |
| 4 | 0.747 | networking.mdx | Using External Resources | 3 | 0 |

<details><summary>Context returned</summary>

~~~~
Source: https://docs.discord.com/developers/activities/building-an-activity#calling-external-resources-from-your-activity
[Building Your First Activity in Discord > Step 5: Authorizing & authenticating users > Calling external resources from your activity]
Before we call your backend activity server, we need to be aware of the Discord proxy and understand how to avoid any Content Security Policy (CSP) issues.  
Learn more about this topic in the guides for [Constructing a Full URL](https://docs.discord.com/developers/activities/development-guides/networking#construct-a-full-url) and [Using External Resources](https://docs.discord.com/developers/activities/development-guides/networking#using-external-resources).

---

Source: https://docs.discord.com/developers/activities/development-guides/local-development#url-mapping
[Local Development > Run Your Application Locally > URL Mapping]
Activities in Discord are "sandboxed" via a Discord proxy. This is done to hide the users' IP addresses, your application's IP addresses, and to block URLs from known malicious endpoints. As an application owner, you can configure the proxy to allow network requests to external endpoints.  
Because your application is "sandboxed", it will be unable to make network requests to external URLs. Let's say you want request `https://some-api.com`. To enable reaching this url from inside your application, you will create a new url mapping, with the `PREFIX` set to
`/api` and `TARGET` set to `some-api.com`. Now you can make requests to `/api` from inside of your application, which will be forwarded, via Discord's proxy to `some-api.com`.  
#### How to set a URL Mapping  
To add or modify your application's URL mappings, click on [Activities -> URL Mappings](https://discord.com/developers/applications/select/embedded/url-mappings) and set the prefix and target values for each mapping as needed.  
[Image: Configuring your URL Mapping]  
#### Prefix/Target formatting rules  
- URL mappings can utilize any url protocol, (https, wss, ftp, etc...), which is why the URL target should not include a protocol. For example, for a URL target, do not put `https://your-url.com`, instead, omit `https://` and use `your-url.com`.
- Parameter matching can be used to help map external domain urls. For example, if an external url has many subdomains, such as `foo.google.com`, `bar.google.com`, then you could use the following mapping:
| PREFIX                | TARGET                   |
|-----------------------|--------------------------|
| `/google/{subdomain}` | `{subdomain}.google.com` |
- Targets must point to a directory; setting a target to a file (e.g. `example.com/index.html`) is unsupported and may lead to unexpected behavior.
- Because of how URL globbing works, if you have multiple prefix urls with the same initial path, you must place the shortest of the prefix paths last in order for each url mapping to be reachable. For example, if you have `/foo` and `/foo/bar`, you must place the url `/foo/bar` before `/foo` or else the mapping for `/foo/bar` will never be reached.  
| ✅ DO                                                        | ❌ DON'T                                                         |
| ✅ DO                                                        | ❌ DON'T                                                         |
|--------------------------------------------------------------|------------------------------------------------------------------|
| Requests mapped correctly                                    | Requests to /foo/bar will incorrectly be sent to `foo.com`       |
| [Image: url-mapping-do.png] | [Image: url-mapping-dont.png] |  
#### Exceptions  
The aforementioned "sandbox" is enforced by a [Content Security Policy (CSP)](https://developer.mozilla.org/en-US/docs/Web/HTTP/CSP). We have some notable exceptions to our CSP, meaning application clients may make requests to these URLs without hitting the proxy and therefore without establishing mappings. Notable exceptions include:  
- `https://discord.com/api/`
- `https://canary.discord.com/api/`
- `https://ptb.discord.com/api/`
- `https://cdn.discordapp.com/attachments/`
- `https://ptb.discord.com/api/`
- `https://cdn.discordapp.com/attachments/`
- `https://cdn.discordapp.com/avatars/`
- `https://cdn.discordapp.com/icons/`
- `https://media.discordapp.net/attachments/`
- `https://media.discordapp.net/avatars/`
- `https://media.discordapp.net/icons/`

---

Source: https://docs.discord.com/developers/activities/development-guides/networking#security-considerations
[Networking > Security Considerations]
#### Trusting Client Data  
Do not trust data coming from the Discord client as truth. It's fine to use this data in your application locally, but assume any data coming from the Discord Client could be falsified. That includes data about the current user, their nitro status, their current channel, etc. If you need this information in a trusted manner, contact Discord API directly from your application's server, with the user token you received from completing the OAuth2 flow.  
Furthermore, data coming from the Discord client is not sanitized beforehand.  Things like usernames and channel names are arbitrary user input.  Make sure to sanitize these strings or use `.textContent` (for example) to display them safely in your UI.  
#### Using Cookies  
To set a cookie for your activity to use in network requests through the proxy, make sure the cookie's domain matches your app's full `{clientId}.discordsays.com` domain. You will also need to explicitly set `SameSite=None Partitioned` on the cookie. `SameSite=None` is needed as browsers refuse to store or send cookies with higher restriction levels for any navigation within an iframe. `Partitioned` then limits the use of that cookie to only Discord's iframes.  
Rest assured: other activities will not be able to make requests with your activity's cookie, thanks to the Content Security Policy (CSP) limiting requests only to your own app's proxy.

---

Source: https://docs.discord.com/developers/activities/development-guides/networking#using-external-resources
[Networking > Using External Resources]
Activities in Discord are "sandboxed" via a Discord proxy. This is done to hide the users' IP addresses as well as block URLs from known malicious endpoints. To achieve this, the Discord Developer Portal has a section for [configuring URL Mappings](https://docs.discord.com/developers/activities/development-guides/local-development#url-mapping) for your application.  
One edge-case of URL mappings is that third-party NPM modules or other resources may reference external (non-sandboxed) urls.  
For example, if your application has an npm module that attempts to make an http request to https://foo.library.com, the request will fail with a `blocked:csp` error.  
To get around this limitation there are several options to consider:  
- Fork the library (to use mapped urls)
- Utilize a post-install utility such as [patch-package](https://www.npmjs.com/package/patch-package)
- Use our Embedded App SDK's `patchUrlMappings` API  
In the above scenario, we recommend using the `patchUrlMappings` API, as it will allow a smooth transition from the non-sandboxed dev environment to the production environment.  
This method call takes an array of "mappings" which will transform any external network requests to the mappings you've defined.  
See the example below:  
- In this example, imagine you have a third-party library which makes an HTTP request to foo.com
- In the developer portal, create a mapping like this: `/foo` -> `foo.com`
- Then in your code, when initializing the SDK, you will make a function call.  
```javascript
- Then in your code, when initializing the SDK, you will make a function call.  
```javascript
import {patchUrlMappings} from '@discord/embedded-app-sdk';
const isProd = process.env.NODE_ENV === 'production'; // Actual dev/prod env check may vary for you
async function setupApp() {
if (isProd) {
patchUrlMappings([{prefix: '/foo', target: 'foo.com'}]);
}
// start app initialization after this....
}
```  
Note:
Note: `patchUrlMappings` is modifying your browser's `fetch`, `WebSocket`, and `XMLHttpRequest.prototype.open` global variables. Depending on the library, you may see side effects from using this helper function. It should be used only when necessary.
~~~~
</details>

### Docs only (Invalid Shard)
**Question:** What is the Gateway Close Event code for Invalid Shard, and can you reconnect?

| rank | similarity | page | section | chunks | subsections |
|---|---|---|---|---|---|
| 1 | 0.656 | local-development.mdx | Run Your Application Locally > Running Your Application Through A Network Tunnel | 2 | 0 |
| 2 | 0.645 | production-readiness.mdx | Static IP Addresses | 1 | 0 |
| 3 | 0.635 | production-readiness.mdx | Handling Rate Limits | 1 | 0 |
| 4 | 0.634 | hosting-on-cloudflare-workers.mdx | Code deep dive | 3 | 0 |

<details><summary>Context returned</summary>

~~~~
Source: https://docs.discord.com/developers/activities/development-guides/local-development#running-your-application-through-a-network-tunnel
[Local Development > Run Your Application Locally > Running Your Application Through A Network Tunnel]
Although it is possible to test your application locally, we recommend developing and testing against the Discord proxy. This is helpful to make sure all URLs behave as expected before your application runs in production. One technique to enable testing locally against the proxy is to use a network tunneling tool, such as [cloudflared](https://github.com/cloudflare/cloudflared#installing-cloudflared). A typical pattern is for each developer to have their own "development-only" application. To set up a local environment to run through Discord's proxy, you will need to do the following:  
1. Create a new application in the Discord Developer portal.
2. Enable Activities for your app.
3. Set up the application's [URL mapping](https://docs.discord.com/developers/activities/development-guides/local-development#url-mapping).
4. Locally, spin up your web server.
5. Install and run a tunnel solution, such as [cloudflared](https://github.com/cloudflare/cloudflared#installing-cloudflared). You will point it to your local web server.  
Note:
Your web server can be HTTP and your network tunnel can upgrade the connection to HTTPS.  
If using cloudflared, you will run the following command, replace `3000` with your web server's port.  
```
cloudflared tunnel --url http://localhost:3000
```  
Once you run this command, you will receive your publicly accessible network tunnel address from cloudflared.
```
Your quick Tunnel has been created! Visit it at (it may take some time to be reachable):
https://funky-jogging-bunny.trycloudflare.com
```  
In the Discord Developer Portal, update the Application URL mapping for `/` url to `funky-jogging-bunny.trycloudflare.com` to match your network tunnel address and save your changes.  
[Image: Configuring your URL Mapping]  
Warning:
If you do not own the URL that you are using to host the application (i.e. ngrok's free tier), someone else could claim that domain and host a malicious site in its place. Please be aware of these risks, and if you have to use a domain you do not own, be sure to reset your URL mapping when you are done using the tunnel.  
Follow the instructions for [Launching your Application from the Discord Client](https://docs.discord.com/developers/activities/development-guides/local-development#launch-your-application-from-the-discord-client). Application URL Override should not be enabled.

---

Source: https://docs.discord.com/developers/activities/development-guides/production-readiness#static-ip-addresses
[Production Readiness > Static IP Addresses]
If your application's server is utilizing a dynamically assigned IP address (this is standard for cloud functions), there is a non-zero chance that you will inherit from a previous bad actor an IP address which has been banned by Cloudflare. In this scenario any egress traffic from the IP address directed towards Discord's API will be banned for up-to an hour. The best way to mitigate this situation is to set up a static IP address for all of your application server's egress traffic to be routed through.

---

Source: https://docs.discord.com/developers/activities/development-guides/production-readiness#handling-rate-limits
[Production Readiness > Handling Rate Limits]
Be sure network requests made by your application's client and server will be able to respect Discord API's rate limiting [as described here](https://docs.discord.com/developers/topics/rate-limits).  
See [this implementation in the Activity Starter project](https://github.com/discord/embedded-app-sdk-examples/blob/main/discord-activity-starter/packages/server/src/utils.ts) for an example of how to respect the `retry_after` header when you receive a 429 error.

---

Source: https://docs.discord.com/developers/tutorials/hosting-on-cloudflare-workers#code-deep-dive
[Hosting a Reddit API Discord app on Cloudflare Workers > Code deep dive]
Most of the interesting code in this app lives in `src/server.js`. Cloudflare Workers require exposing a `fetch` function, which is called as the entry point for each request. This code will largely do two things for us: validate the request is valid and actually came from Discord, and hand the request over to a router to help give us a little more control over execution.  
```js
export default {
/**
* Every request to a worker will start in the `fetch` method.
* Verify the signature with the request, and dispatch to the router.
* @param {*} request A Fetch Request object
* @param {*} env A map of key/value pairs with env vars and secrets from the cloudflare env.
* @returns
*/
async fetch(request, env) {
if (request.method === 'POST') {
// Using the incoming headers, verify this request actually came from discord.
const signature = request.headers.get('x-signature-ed25519');
const timestamp = request.headers.get('x-signature-timestamp');
const body = await request.clone().arrayBuffer();
const isValidRequest = verifyKey(
body,
signature,
timestamp,
env.DISCORD_PUBLIC_KEY
);
if (!isValidRequest) {
console.error('Invalid Request');
return new Response('Bad request signature.', { status: 401 });
}
}
// Dispatch the request to the appropriate route
return router.handle(request, env);
},
};
```  
All of the API calls from Discord in this example will be POSTed to `/`. From here, we will use the [`discord-interactions`](https://github.com/discord/discord-interactions-js) npm module to help us interpret the event, and to send results.  
```js
/**
* Main route for all requests sent from Discord.  All incoming messages will
* include a JSON payload described here:
* /developers/docs/interactions/receiving-and-responding#interaction-object
*/
router.post('/', async (request, env) => {
const message = await request.json();
console.log(message);
if (message.type === InteractionType.PING) {
// The `PING` message is used during the initial webhook handshake, and is
// required to configure the webhook in the developer portal.
console.log('Handling Ping request');
return new JsonResponse({
type: InteractionResponseType.PONG,
});
}
if (message.type === InteractionType.APPLICATION_COMMAND) {
// Most user commands will come as `APPLICATION_COMMAND`.
switch (message.data.name.toLowerCase()) {
case AWW_COMMAND.name.toLowerCase(): {
console.log('handling cute request');
const cuteUrl = await getCuteUrl();
return new JsonResponse({
type: InteractionResponseType.CHANNEL_MESSAGE_WITH_SOURCE,
data: {
content: cuteUrl,
},
});
}
case INVITE_COMMAND.name.toLowerCase(): {
const applicationId = env.DISCORD_APPLICATION_ID;
const INVITE_URL = `https://discord.com/oauth2/authorize?client_id=${applicationId}&scope=applications.commands`;
return new JsonResponse({
type: InteractionResponseType.CHANNEL_MESSAGE_WITH_SOURCE,
data: {
content: INVITE_URL,
flags: InteractionResponseFlags.EPHEMERAL,
},
});
}
default:
console.error('Unknown Command');
return new JsonResponse({ error: 'Unknown Type' }, { status: 400 });
}
}

console.error('Unknown Type');
return new JsonResponse({ error: 'Unknown Type' }, { status: 400 });
});
```
~~~~
</details>

### Both tools, turn 1
**Question:** What are Linked Roles in Discord?

| rank | similarity | page | section | chunks | subsections |
|---|---|---|---|---|---|
| 1 | 0.892 | configuring-app-metadata-for-linked-roles.mdx | Configuring App Metadata for Linked Roles | 1 | 0 |
| 2 | 0.798 | configuring-app-metadata-for-linked-roles.mdx | Trying it out > Acquiring the role | 1 | 0 |
| 3 | 0.792 | configuring-app-metadata-for-linked-roles.mdx | Registering your metadata schema | 1 | 0 |
| 4 | 0.777 | configuring-app-metadata-for-linked-roles.mdx | Creating an app | 1 | 0 |

<details><summary>Context returned</summary>

~~~~
Source: https://docs.discord.com/developers/tutorials/configuring-app-metadata-for-linked-roles
[Configuring App Metadata for Linked Roles]
Linked roles are a type of role in Discord that requires a user to connect to 3rd-party services and meet defined criteria. A role's criteria could just include the user connecting to that service, but it's often more narrow—like having a verified account, having certain stats, or having more than a certain number of followers.  
Apps can define their own [role connection metadata](https://docs.discord.com/developers/resources/application-role-connection-metadata), which admins can use to configure linked roles in servers where that app is installed. Apps must also set up an [OAuth2 flow](https://docs.discord.com/developers/topics/oauth2) to allow users to authenticate and grant the required `role_connections.write` scope.  
This tutorial walks through building a Discord app in JavaScript with linked roles support.  
Note:
All of the sample code used in this tutorial can be found in the [`linked-roles-sample` GitHub repo](https://github.com/discord/linked-roles-sample)

---

Source: https://docs.discord.com/developers/tutorials/configuring-app-metadata-for-linked-roles#acquiring-the-role
[Configuring App Metadata for Linked Roles > Trying it out > Acquiring the role]
To acquire your newly created role, click the server name in the upper left corner of the screen, and select `Linked Roles`. Click on your role, and it will present the opportunity to connect your account.  
Note:
When you connect your account, one of the scopes requested in the OAuth flow is `role_connections.write`, which is required for an app to update a user's role connection information.  
[Image: Connect accounts]  
Click on the linked role criteria. This should lead to the Discord OAuth2 consent screen. Click `Authorize`, and then return to Discord.  
[Image: Consent Dialog]  
After returning to Discord, you should see your account granted the linked role.  
[Image: Connected]  
Finally, create a new private channel, and add the new linked role.

---

Source: https://docs.discord.com/developers/tutorials/configuring-app-metadata-for-linked-roles#registering-your-metadata-schema
[Configuring App Metadata for Linked Roles > Registering your metadata schema]
As a one-time step, you must tell Discord which metadata fields you are going to allow admins to use for linked roles associated with your app.  
To configure connection metadata for your app, you'll call the [PUT /users/@me/applications/&lt;application_id&gt;/role-connection](https://docs.discord.com/developers/resources/application-role-connection-metadata#update-application-role-connection-metadata-records) method with [application connection role metadata](https://docs.discord.com/developers/resources/application-role-connection-metadata#application-role-connection-metadata-object). In the sample app, this is handled in [`src/register.js`](https://github.com/discord/linked-roles-sample/blob/main/src/register.js), and can be run via the command line.  
Go back to Glitch, click the **terminal** tab, and run the following command:  
```
$ node src/register.js
```  
[Image: Register Metadata Schema]

---

Source: https://docs.discord.com/developers/tutorials/configuring-app-metadata-for-linked-roles#creating-an-app
[Configuring App Metadata for Linked Roles > Creating an app]
The first thing we’ll do is create an app through the [developer dashboard](https://discord.com/developers/applications). If you already have an app created, you can jump right to the [Running your app](https://docs.discord.com/developers/tutorials/configuring-app-metadata-for-linked-roles#running-your-app) section.  
Note:
Basic steps to create an app are outlined below, but a more detailed walkthrough is in the [Getting Started guide](https://docs.discord.com/developers/quick-start/getting-started).  
- Navigate to the [developer dashboard](https://discord.com/developers/applications)
- Click **New Application** in the upper right corner, then select a name and create your app
- Click on the [**Bot** tab](https://discord.com/developers/applications/select/bot) on the left sidebar. On that page, click **Reset Token** and store the token somewhere safe (like in a password manager)  
Warning:
Bot tokens are used to authorize API requests and carry your bot's permissions, making them highly sensitive. Never share your token or check it into any kind of version control.
~~~~
</details>

### Both tools, turn 2 (rewritten)
**Question:** Which .env variables are needed for the linked roles tutorial?

| rank | similarity | page | section | chunks | subsections |
|---|---|---|---|---|---|
| 1 | 0.706 | configuring-app-metadata-for-linked-roles.mdx | Configuring App Metadata for Linked Roles | 1 | 0 |
| 2 | 0.703 | configuring-app-metadata-for-linked-roles.mdx | Trying it out > Creating the linked role | 1 | 0 |
| 3 | 0.697 | configuring-app-metadata-for-linked-roles.mdx | Running your app | 1 | 2 |
| 4 | 0.684 | configuring-app-metadata-for-linked-roles.mdx | Registering your metadata schema | 1 | 0 |

<details><summary>Context returned</summary>

~~~~
Source: https://docs.discord.com/developers/tutorials/configuring-app-metadata-for-linked-roles
[Configuring App Metadata for Linked Roles]
Linked roles are a type of role in Discord that requires a user to connect to 3rd-party services and meet defined criteria. A role's criteria could just include the user connecting to that service, but it's often more narrow—like having a verified account, having certain stats, or having more than a certain number of followers.  
Apps can define their own [role connection metadata](https://docs.discord.com/developers/resources/application-role-connection-metadata), which admins can use to configure linked roles in servers where that app is installed. Apps must also set up an [OAuth2 flow](https://docs.discord.com/developers/topics/oauth2) to allow users to authenticate and grant the required `role_connections.write` scope.  
This tutorial walks through building a Discord app in JavaScript with linked roles support.  
Note:
All of the sample code used in this tutorial can be found in the [`linked-roles-sample` GitHub repo](https://github.com/discord/linked-roles-sample)

---

Source: https://docs.discord.com/developers/tutorials/configuring-app-metadata-for-linked-roles#creating-the-linked-role
[Configuring App Metadata for Linked Roles > Trying it out > Creating the linked role]
To try out the app, we'll create a linked role in a server where you have admin permissions. Open up the **Server Settings**, select **Roles**, and click on `Create Role`.  
Give the role a name, save it, then click on `Links`. Click the `Add requirement` button, and you should see your bot in the list of available Apps. Click on it, and you will see a setup screen where you can configure specific criteria for your role.  
[Image: Verification Setup]

---

Source: https://docs.discord.com/developers/tutorials/configuring-app-metadata-for-linked-roles#running-your-app
[Configuring App Metadata for Linked Roles > Running your app]
All of the code used in the example app can be found in the [GitHub repository](https://github.com/discord/linked-roles-sample).

[Configuring App Metadata for Linked Roles > Running your app > Remix the project]
This guide uses Glitch, which allows you to quickly clone and develop an app from within your browser. There are also instructions on developing locally using ngrok in the README if you'd prefer.  
Note:
While Glitch is great for development and testing, [it has technical limitations](https://help.glitch.com/kb/article/17-technical-restrictions/) so other hosting providers should be considered for production apps.  
To start, [remix (or clone) the Glitch project 🎏](https://glitch.com/edit/#!/remix/linked-role-discord-bot)  
When you remix the project, you'll see a new Glitch project with a unique name similar to this:  
[Image: Glitch Remix]  
#### Project structure  
All of the files for the project are on the left-hand side. Here's a quick glimpse at the structure:  
```
├── assets     -> images used in this tutorial
├── src
├──├── config.js  -> Parsing of local configuration
├──├── discord.js -> Discord specific auth & API wrapper
├──├── register.js -> Tool to register the metadata schema
├──├── server.js  -> Main entry point for the application
├──├── storage.js -> Provider for storing OAuth2 tokens
├── .env -> your credentials and IDs
├── .gitignore
├── package.json
└── README.md
```

[Configuring App Metadata for Linked Roles > Running your app > Configure your app]
There's already some code in your `server.js` file, but you’ll need your app’s token and ID to make requests. All of your credentials can be stored directly in the `.env` file.  
Warning:
It bears repeating that you should never check any credentials or secrets into source control. The getting started project's `.gitignore` comes pre-loaded with `.env` to prevent it.  
First, copy your bot user’s token from earlier and paste it in the `DISCORD_TOKEN` variable in your `.env` file.  
Next, navigate to your [app settings in the developer portal](https://discord.com/developers/applications), and navigate to [OAuth2 -> General](https://discord.com/developers/applications/select/oauth2). Copy the Client ID and Client Secret for your application, and paste the values as `DISCORD_CLIENT_ID` and `DISCORD_CLIENT_SECRET` in your `.env`.  
[Image: Configure OAuth2]  
Now, we need to set the Redirect URL that will be used for our OAuth2 flow. Go back to Glitch, and click the `Share` button for your project. Copy the public live URL for your app:  
[Image: Glitch Share]
[Image: Glitch Share]  
Go back to the [OAuth2 -> General](https://discord.com/developers/applications/select/oauth2) tab in the Discord developer portal, and add a new redirect for your app using the Glitch URL and the `/discord-oauth-callback` route. Copy this URL, then paste it as `DISCORD_REDIRECT_URI` in your `.env`.  
Go to the [General Information tab](https://discord.com/developers/applications/select/information) in the developer portal, and scroll down to the `Linked Roles Verification Url` field. Paste the base URL to your Glitch app, add the `/linked-role` route, then save.  
Note:
For the Glitch project used in the screenshots, the verification URL would be `https://adjoining-crawling-yamamomo.glitch.me/linked-role`  
[Image: Verify endpoint]  
Finally, to generate a unique cookie secret, go back to Glitch, and click on the `Terminal` tab. Run the following commands:
```
$ node
crypto.randomUUID()
```  
Copy the randomly generated UUID, and paste it into your `.env` as `COOKIE_SECRET`. Your `.env` should look something like this:  
```
DISCORD_CLIENT_ID: <your OAuth2 client Id>
DISCORD_CLIENT_SECRET: <your OAuth2 client secret>
DISCORD_TOKEN: <your bot token>
DISCORD_REDIRECT_URI: https://<your-project-name>.glitch.me/discord-oauth-callback
COOKIE_SECRET: <random generated UUID>
```

---

Source: https://docs.discord.com/developers/tutorials/configuring-app-metadata-for-linked-roles#registering-your-metadata-schema
[Configuring App Metadata for Linked Roles > Registering your metadata schema]
As a one-time step, you must tell Discord which metadata fields you are going to allow admins to use for linked roles associated with your app.  
To configure connection metadata for your app, you'll call the [PUT /users/@me/applications/&lt;application_id&gt;/role-connection](https://docs.discord.com/developers/resources/application-role-connection-metadata#update-application-role-connection-metadata-records) method with [application connection role metadata](https://docs.discord.com/developers/resources/application-role-connection-metadata#application-role-connection-metadata-object). In the sample app, this is handled in [`src/register.js`](https://github.com/discord/linked-roles-sample/blob/main/src/register.js), and can be run via the command line.  
Go back to Glitch, click the **terminal** tab, and run the following command:  
```
$ node src/register.js
```  
[Image: Register Metadata Schema]
~~~~
</details>
