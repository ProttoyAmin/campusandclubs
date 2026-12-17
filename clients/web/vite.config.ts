import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import path from "path";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");

  return {
    plugins: [react(), tailwindcss()],
    build: {
      ssr: true,
    },
    server: {
      port: Number(env.VITE_WEB_PORT),
      proxy: {
        "/api": {
          target: env.VITE_PUBLIC_API_URL,
          changeOrigin: true,
        },
      },
      allowedHosts: [
        "radiosensitive-contemptibly-brittni.ngrok-free.dev"
      ]
    },
    resolve: {
      alias: {
        "@": path.resolve(__dirname, "./src"),
      },
    },
  };
});
