import { useEffect, useState } from "react";
import type { AppPage } from "@/types/turnguard";

/** Router dựa trên hash (#/...) để tải lại trang vẫn mở đúng phiên, không cần cấu hình server. */
export interface Route {
  page: AppPage;
  conversationId?: string;
}

const SLUGS: Record<AppPage, string> = {
  home: "",
  workspace: "phan-tich",
  replay: "tinh-huong-mau",
  "how-it-works": "cach-hoat-dong",
  status: "trang-thai",
};

export function parseHash(hash: string): Route {
  const parts = hash.replace(/^#\/?/, "").split("/").filter(Boolean);
  const page = (Object.keys(SLUGS) as AppPage[]).find((p) => SLUGS[p] === (parts[0] ?? "")) ?? "home";
  return { page, conversationId: page === "workspace" ? parts[1] : undefined };
}

export function routeToHash({ page, conversationId }: Route): string {
  const base = `#/${SLUGS[page]}`;
  return conversationId ? `${base}/${encodeURIComponent(conversationId)}` : base;
}

export function navigateTo(route: Route, replace = false) {
  const hash = routeToHash(route);
  if (window.location.hash === hash) return;
  if (replace) window.history.replaceState(null, "", hash);
  else window.location.hash = hash;
  if (replace) window.dispatchEvent(new HashChangeEvent("hashchange"));
}

export function useRoute(): Route {
  const [route, setRoute] = useState<Route>(() => parseHash(window.location.hash));
  useEffect(() => {
    const onChange = () => setRoute(parseHash(window.location.hash));
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  return route;
}
