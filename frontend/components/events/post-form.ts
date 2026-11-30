"use client";

/** Multipart POST with Django's CSRF header (openapi-fetch would JSON-encode the body). */
export async function postForm(url: string, form: FormData) {
  const token = () => document.cookie.split("; ").find((c) => c.startsWith("csrftoken="))?.split("=")[1];
  if (!token()) await fetch("/api/auth/csrf/", { credentials: "same-origin" });
  return fetch(url, {
    method: "POST",
    body: form,
    credentials: "same-origin",
    headers: { "X-CSRFToken": token() ?? "" },
  });
}
