import { defineConfig } from "wxt";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  manifestVersion: 3,
  manifest: {
    name: "CareerPulse",
    permissions: ["activeTab", "storage"],
    host_permissions: ["http://127.0.0.1/*"],
  },
  vite: () => ({ plugins: [tailwindcss()] }),
});
