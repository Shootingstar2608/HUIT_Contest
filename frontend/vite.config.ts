import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import path from "node:path";

// Backend FastAPI (mặc định cổng 8000). Khi chạy `npm run dev`, mọi request /api
// được chuyển tiếp sang backend nên frontend chỉ cần gọi đường dẫn tương đối.
const backend = process.env.TURNGUARD_API ?? "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: { "@": path.resolve(__dirname, "./src") },
  },
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: { "/api": backend },
  },
});
