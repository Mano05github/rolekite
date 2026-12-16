import { defineConfig } from "vite";
import { readFileSync } from "node:fs";

// The design review is also usable by opening dist/index.html directly, offline.
export default defineConfig({
  base: "./",
  build: {
    assetsInlineLimit: 2000000,
    cssCodeSplit: false,
    modulePreload: false,
  },
  plugins: [
    {
      name: "standalone-design-review",
      enforce: "post",
      generateBundle(_, bundle) {
        const html = bundle["index.html"];
        if (!html || html.type !== "asset") return;
        let content = String(html.source);
        for (const [name, file] of Object.entries(bundle)) {
          if (file.type === "chunk" && file.isEntry) {
            content = content.replace(
              /<script\b[^>]*\bsrc="[^"]+"[^>]*><\/script>/,
              () =>
                '<script type="module">' +
                file.code.replace(/<\/script/gi, "<\\/script") +
                "</script>",
            );
            delete bundle[name];
          } else if (name.endsWith(".css") && file.type === "asset") {
            content = content.replace(
              /<link\b[^>]*rel="stylesheet"[^>]*>/,
              () => "<style>" + file.source + "</style>",
            );
            delete bundle[name];
          }
        }
        const notices = [
          "@fontsource-variable/source-sans-3",
          "@fontsource/spectral",
          "lucide-react",
          "react",
          "react-dom",
          "scheduler",
        ]
          .map(
            (pkg) =>
              pkg +
              "\n" +
              readFileSync(
                new URL("./node_modules/" + pkg + "/LICENSE", import.meta.url),
                "utf8",
              ),
          )
          .join("\n\n");
        html.source = content.replace(
          "</body>",
          () =>
            '<script type="text/plain" id="third-party-notices">' +
            notices +
            "</script></body>",
        );
      },
    },
  ],
});
