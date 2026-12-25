import fs from 'node:fs';
import path from 'node:path';
import type { IncomingMessage, ServerResponse } from 'node:http';
import { fileURLToPath } from 'node:url';
import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig, type Plugin } from 'vite';

import { reticle } from '@reticlehq/vite-plugin';
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const AVATAR_DIR = path.resolve(__dirname, '../assets/predefined-avatars');
const AVATAR_FILE_RE = /^[a-z0-9-]+\.(png|json)$/;
const AVATAR_URL_PREFIX = '/assets/predefined-avatars/';

function serveAvatarAsset(req: IncomingMessage, res: ServerResponse, next: () => void) {
  const urlPath = (req.url ?? '').split('?')[0];
  if (!urlPath.startsWith(AVATAR_URL_PREFIX)) {
    next();
    return;
  }
  const filename = urlPath.slice(AVATAR_URL_PREFIX.length);
  if (!AVATAR_FILE_RE.test(filename)) {
    res.statusCode = 404;
    res.end('Not found');
    return;
  }
  const target = path.join(AVATAR_DIR, filename);
  if (!fs.existsSync(target)) {
    res.statusCode = 404;
    res.end('Not found');
    return;
  }
  res.setHeader(
    'Content-Type',
    filename.endsWith('.json') ? 'application/json; charset=utf-8' : 'image/png',
  );
  res.setHeader('Cache-Control', 'public, max-age=3600');
  fs.createReadStream(target).pipe(res);
}

function predefinedAvatarsStaticPlugin(): Plugin {
  return {
    name: 'predefined-avatars-static',
    configureServer(server) {
      server.middlewares.use(serveAvatarAsset);
    },
    configurePreviewServer(server) {
      server.middlewares.use(serveAvatarAsset);
    },
    closeBundle() {
      const outDir = path.resolve(__dirname, 'dist/assets/predefined-avatars');
      fs.mkdirSync(outDir, { recursive: true });
      for (const entry of fs.readdirSync(AVATAR_DIR)) {
        if (AVATAR_FILE_RE.test(entry)) {
          fs.copyFileSync(path.join(AVATAR_DIR, entry), path.join(outDir, entry));
        }
      }
    },
  };
}

const proxyTarget = process.env.VITE_API_PROXY_TARGET || 'http://127.0.0.1:8000';

export default defineConfig({
  plugins: [reticle(), react(), tailwindcss(), predefinedAvatarsStaticPlugin()],
  server: {
    host: '127.0.0.1',
    port: 5173,
    fs: {
      allow: ['..'],
    },
    proxy: {
      '/api/v1': {
        target: proxyTarget,
        changeOrigin: true,
      },
    },
  },
  preview: {
    host: '127.0.0.1',
    port: 4173,
    proxy: {
      '/api/v1': {
        target: proxyTarget,
        changeOrigin: true,
      },
    },
  },
});
