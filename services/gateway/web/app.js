// Frontend mínimo del Blog CMS. Habla con los microservicios a través del gateway (/api/...).
// Todo el contenido de usuarios se inserta con textContent para evitar XSS.
const PAGE = 10;
let token = localStorage.getItem("token");
let me = null;
let offset = 0;
let authMode = "login";
let currentComments = [];

const $ = (id) => document.getElementById(id);
const views = ["view-list", "view-post", "view-auth", "view-editor"];

function show(view) {
  views.forEach((v) => ($(v).hidden = v !== view));
  say("");
}

function say(text, ok = false) {
  $("message").textContent = text;
  $("message").className = ok ? "ok" : "";
}

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.json) {
    headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(options.json);
  }
  const res = await fetch(path, { ...options, headers });
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = Array.isArray(data.detail) ? "Datos inválidos" : data.detail;
    throw new Error(detail || `Error ${res.status}`);
  }
  return data;
}

function fmtDate(iso) {
  return new Date(iso).toLocaleString("es-MX", { dateStyle: "medium", timeStyle: "short" });
}

function renderNav() {
  const nav = $("nav");
  nav.replaceChildren();
  if (me) {
    nav.append(el("span", `${me.username} (${me.role})`));
    const write = el("button", "Escribir");
    write.onclick = () => show("view-editor");
    const out = el("button", "Salir", "secondary");
    out.onclick = () => {
      token = null;
      me = null;
      localStorage.removeItem("token");
      renderNav();
      loadPosts(true);
    };
    nav.append(write, out);
  } else {
    const login = el("button", "Entrar");
    login.onclick = () => openAuth("login");
    const register = el("button", "Registrarse", "secondary");
    register.onclick = () => openAuth("register");
    nav.append(login, register);
  }
}

function openAuth(mode) {
  authMode = mode;
  const isRegister = mode === "register";
  $("auth-title").textContent = isRegister ? "Crear cuenta" : "Entrar";
  $("auth-submit").textContent = isRegister ? "Crear cuenta" : "Entrar";
  $("email-field").hidden = !isRegister;
  $("auth-form").email.required = isRegister;
  show("view-auth");
}

async function loadMe() {
  if (!token) return;
  try {
    me = await api("/api/auth/me");
  } catch {
    token = null;
    localStorage.removeItem("token");
  }
}

async function loadPosts(reset = false) {
  if (reset) {
    offset = 0;
    $("posts").replaceChildren();
  }
  show("view-list");
  try {
    const posts = await api(`/api/posts?limit=${PAGE}&offset=${offset}`);
    posts.forEach((p) => {
      const card = el("div", undefined, "card");
      card.append(el("h3", p.title), el("div", `${p.author_name} · ${fmtDate(p.created_at)}`, "meta"));
      card.append(el("p", p.body.length > 200 ? p.body.slice(0, 200) + "…" : p.body));
      card.onclick = () => openPost(p.id);
      $("posts").append(card);
    });
    offset += posts.length;
    $("more").hidden = posts.length < PAGE;
    if (offset === 0) $("posts").append(el("p", "Todavía no hay publicaciones.", "meta"));
  } catch (err) {
    say(err.message);
  }
}

async function openPost(id) {
  show("view-post");
  try {
    const [post, comments] = await Promise.all([api(`/api/posts/${id}`), api(`/api/posts/${id}/comments`)]);
    const article = $("post");
    article.replaceChildren(el("h2", post.title), el("div", `${post.author_name} · ${fmtDate(post.created_at)}`, "meta"));
    if (post.cover_media_id) {
      const img = el("img", undefined, "cover");
      img.src = `/api/media/${post.cover_media_id}`;
      img.alt = `Portada de ${post.title}`;
      article.append(img);
    }
    article.append(el("div", post.body, "body"));
    if (me && (me.id === post.author_id || me.role === "admin")) {
      const del = el("button", "Borrar publicación", "danger");
      del.onclick = async () => {
        if (!confirm("¿Borrar esta publicación?")) return;
        try {
          await api(`/api/posts/${id}`, { method: "DELETE" });
          await loadPosts(true);
          say("Publicación borrada", true);
        } catch (err) {
          say(err.message);
        }
      };
      article.append(del);
    }
    renderComments(comments);
    $("comment-form").hidden = !me;
    $("comment-form").dataset.postId = id;
  } catch (err) {
    say(err.message);
  }
}

function renderComments(comments) {
  currentComments = comments;
  const box = $("comments");
  box.replaceChildren();
  if (comments.length === 0) box.append(el("p", "Sin comentarios.", "meta"));
  comments.forEach((c) => {
    const row = el("div", undefined, "comment");
    row.append(el("div", `${c.author_name} · ${fmtDate(c.created_at)}`, "meta"), el("div", c.body, "body"));
    box.append(row);
  });
}

$("auth-form").onsubmit = async (event) => {
  event.preventDefault();
  const form = event.target;
  const username = form.username.value;
  const password = form.password.value;
  try {
    if (authMode === "register") {
      await api("/api/auth/register", { method: "POST", json: { username, password, email: form.email.value } });
    }
    const data = await api("/api/auth/login", { method: "POST", json: { username, password } });
    token = data.access_token;
    localStorage.setItem("token", token);
    await loadMe();
    form.reset();
    renderNav();
    await loadPosts(true);
  } catch (err) {
    say(err.message);
  }
};

$("post-form").onsubmit = async (event) => {
  event.preventDefault();
  const form = event.target;
  try {
    let coverId = null;
    if (form.cover.files.length > 0) {
      const body = new FormData();
      body.append("file", form.cover.files[0]);
      coverId = (await api("/api/media", { method: "POST", body })).id;
    }
    const post = await api("/api/posts", {
      method: "POST",
      json: { title: form.title.value, body: form.body.value, cover_media_id: coverId },
    });
    form.reset();
    await openPost(post.id);
    say("Publicación creada", true);
  } catch (err) {
    say(err.message);
  }
};

$("comment-form").onsubmit = async (event) => {
  event.preventDefault();
  const form = event.target;
  const id = form.dataset.postId;
  try {
    const created = await api(`/api/posts/${id}/comments`, { method: "POST", json: { body: form.body.value } });
    form.reset();
    // Se agrega el comentario devuelto por el primario en vez de volver a listar:
    // la lista se lee de la réplica y puede ir unos milisegundos atrasada.
    currentComments.push(created);
    renderComments(currentComments);
  } catch (err) {
    say(err.message);
  }
};

$("more").onclick = () => loadPosts();
$("home-link").onclick = (event) => {
  event.preventDefault();
  loadPosts(true);
};

(async () => {
  await loadMe();
  renderNav();
  await loadPosts(true);
})();
