/* CodePilot Nexus - fetch wrapper */
const Api = {
  async _request(method, url, body, isForm) {
    const opts = { method, headers: {} };
    if (body !== undefined) {
      if (isForm) {
        opts.body = body; // FormData - browser sets Content-Type incl. boundary
      } else {
        opts.headers["Content-Type"] = "application/json";
        opts.body = JSON.stringify(body);
      }
    }
    const res = await fetch(url, opts);
    let data = null;
    try { data = await res.json(); } catch (e) { /* no JSON body */ }
    if (!res.ok) {
      const message = (data && data.detail) ? data.detail : `Request failed (${res.status})`;
      throw new Error(message);
    }
    return data;
  },
  get(url) { return this._request("GET", url); },
  post(url, body) { return this._request("POST", url, body || {}); },
  postForm(url, formData) { return this._request("POST", url, formData, true); },
};
