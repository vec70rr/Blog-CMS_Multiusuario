// Prueba de carga con k6 (Fases 3-4 y 7).
//   k6 run -e BASE_URL=http://IP_DEL_BALANCEADOR loadtest/blog.js
// Sin instalar k6 (Cloud Shell o Docker Desktop):
//   docker run --rm -i -e BASE_URL=http://IP grafana/k6 run - < loadtest/blog.js
//
// Los umbrales (thresholds) son los SLOs de docs/slo.md: si no se cumplen, k6 termina con error.
import http from "k6/http";
import { check, sleep } from "k6";

const BASE = __ENV.BASE_URL || "http://localhost:8080";
const PEAK = Number(__ENV.PEAK_VUS || 60);

export const options = {
  insecureSkipTLSVerify: true, // el certificado del gateway es autofirmado
  stages: [
    { duration: "1m", target: 10 },   // calentamiento
    { duration: "3m", target: PEAK }, // rampa: aquí debe dispararse el autoescalado
    { duration: "3m", target: PEAK }, // carga sostenida
    { duration: "1m", target: 0 },    // descenso
  ],
  thresholds: {
    http_req_failed: ["rate<0.005"],                 // SLO 1: disponibilidad >= 99.5 %
    http_req_duration: ["p(95)<500"],                // SLO 2: p95 < 500 ms
    "checks{tipo:publicar}": ["rate>0.99"],          // SLO 3: publicaciones exitosas >= 99 %
  },
};

// Se ejecuta una vez: crea un usuario de prueba y devuelve su token.
export function setup() {
  const username = `carga_${Date.now()}`;
  const password = "Carga-12345";
  const headers = { "Content-Type": "application/json" };
  const reg = http.post(`${BASE}/api/auth/register`,
    JSON.stringify({ username, password, email: `${username}@example.com` }), { headers });
  check(reg, { "registro 201": (r) => r.status === 201 });
  const login = http.post(`${BASE}/api/auth/login`, JSON.stringify({ username, password }), { headers });
  check(login, { "login 200": (r) => r.status === 200 });
  return { username, password, token: login.json("access_token") };
}

export default function (data) {
  const auth = { headers: { "Content-Type": "application/json", Authorization: `Bearer ${data.token}` } };

  // 80 % lecturas: listar y abrir una publicación (van a la réplica de la base).
  const list = http.get(`${BASE}/api/posts?limit=10`);
  check(list, { "lista 200": (r) => r.status === 200 });
  const posts = list.status === 200 ? list.json() : [];
  if (posts.length > 0) {
    const id = posts[Math.floor(Math.random() * posts.length)].id;
    check(http.get(`${BASE}/api/posts/${id}`), { "detalle 200": (r) => r.status === 200 });
  }

  // 15 % escrituras: publicar (van al primario).
  if (Math.random() < 0.15) {
    const res = http.post(`${BASE}/api/posts`,
      JSON.stringify({ title: `Prueba de carga ${Date.now()}`, body: "Texto generado por k6. ".repeat(20) }), auth);
    check(res, { "publicar 201": (r) => r.status === 201 }, { tipo: "publicar" });
  }

  // 5 % inicios de sesión: bcrypt consume CPU y hace escalar a auth-service.
  if (Math.random() < 0.05) {
    const res = http.post(`${BASE}/api/auth/login`,
      JSON.stringify({ username: data.username, password: data.password }),
      { headers: { "Content-Type": "application/json" } });
    check(res, { "login 200": (r) => r.status === 200 });
  }

  sleep(Math.random() * 0.5 + 0.25);
}
