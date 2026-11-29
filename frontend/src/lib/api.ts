const API_BASE = "/api/v1";

// Error s HTTP status kódem, aby volající uměl rozlišit např. 409 (konflikt)
// od obecné chyby; message zůstává backend detail jako dosud.
export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

class ApiClient {
  private accessToken: string | null = null;

  setToken(token: string | null) {
    this.accessToken = token;
    if (token) {
      if (typeof window !== "undefined") {
        localStorage.setItem("access_token", token);
      }
    } else {
      if (typeof window !== "undefined") {
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
      }
    }
  }

  getToken(): string | null {
    if (this.accessToken) return this.accessToken;
    if (typeof window !== "undefined") {
      this.accessToken = localStorage.getItem("access_token");
    }
    return this.accessToken;
  }

  private async request<T>(
    path: string,
    options: RequestInit = {}
  ): Promise<T> {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      ...(options.headers as Record<string, string>),
    };

    const token = this.getToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });

    if (res.status === 401) {
      this.setToken(null);
      // 401 ze samotného loginu znamená špatné údaje; redirect by reloadem
      // stránky umlčel chybovou hlášku formuláře. Přesměrují se jen ostatní
      // endpointy (expirovaný/neplatný token).
      if (path !== "/auth/login" && typeof window !== "undefined") {
        const locale = window.location.pathname.split("/")[1] || "cs";
        window.location.href = `/${locale}/login`;
      }
      throw new ApiError("Unauthorized", 401);
    }

    if (res.status === 204) {
      return undefined as T;
    }

    if (!res.ok) {
      const error = await res.json().catch(() => ({ detail: "Request failed" }));
      // FastAPI vrací u validační chyby 422 detail jako pole objektů s `msg`.
      const detail = Array.isArray(error.detail)
        ? error.detail
            .map((d: { msg?: string } | string) =>
              typeof d === "string" ? d : (d?.msg ?? ""),
            )
            .filter(Boolean)
            .join("; ")
        : error.detail;
      throw new ApiError(detail || "Request failed", res.status);
    }

    return res.json();
  }

  get<T>(path: string) {
    return this.request<T>(path);
  }

  post<T>(path: string, body?: unknown) {
    return this.request<T>(path, {
      method: "POST",
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  patch<T>(path: string, body: unknown) {
    return this.request<T>(path, {
      method: "PATCH",
      body: JSON.stringify(body),
    });
  }

  delete(path: string) {
    return this.request(path, { method: "DELETE" });
  }
}

export const api = new ApiClient();
