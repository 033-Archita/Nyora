# Deploy Nyora

Nyora uses a plain Python container and a static frontend. It does not use Hugging Face Spaces. The backend image is multi-platform; build it for the target architecture or use Docker Buildx. The build downloads the local FastEmbed model into the image so the container can start without fetching a model at runtime.

## A. Oracle VM for the full app

Oracle's Always Free A1 allowance is currently equivalent to 2 OCPUs and 12 GB of memory, with 200 GB of combined boot and block volume storage in the home region. Check the current limits and availability before creating resources ([Oracle Always Free resources](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)). The Compose stack runs the frontend, API, and Caddy on the same VM.

1. Create an Ubuntu 24.04 A1 VM in your home region, using no more than 2 OCPUs and 12 GB of memory. Assign a reserved public IPv4 address so it does not change.
2. Create a free DuckDNS hostname and point it to the VM's public IPv4 address. In the OCI network security list or network security group, allow inbound TCP 80 and 443 from the internet and TCP 22 only from your IP address. Keep port 8000 private. If UFW is enabled, allow SSH and ports 80/443 there as well.
3. Install Docker Engine and the Compose plugin by following the current [official Ubuntu installation instructions](https://docs.docker.com/engine/install/ubuntu/). The docs cover the package repository setup and supported Ubuntu releases.
4. On the VM, clone the repository and create the data directory:

   ```sh
   sudo mkdir -p /opt/nyora/data
   sudo chown -R ubuntu:ubuntu /opt/nyora
   git clone https://github.com/033-Archita/Nyora.git /opt/nyora/app
   ```

   From PowerShell on your computer, copy the six runtime files from `database/` into `/opt/nyora/data/`. The fixture/build report files are not needed. Keep the data out of Git:

   ```powershell
   scp .\database\nyora_slim.db .\database\case_vectors.f16.npy .\database\passage_vectors.f16.npy .\database\case_ids.json .\database\passage_ids.json .\database\vectors_manifest.json ubuntu@YOUR_PUBLIC_IP:/opt/nyora/data/
   ```

   A `MANIFEST.json` is only needed when the app downloads a bundle using `NYORA_DATA_URL`; it is not required when all six runtime files are already present.
5. In `/opt/nyora/app`, create `.env` directly (for example, with `nano .env`). Do not commit it. The project intentionally does not include an environment file in Git:

   ```dotenv
   NYORA_DATA_HOST=/opt/nyora/data
   NYORA_DATA_URL=
   DOMAIN=nyora-api.duckdns.org
   HTTP_PORT=80
   HTTPS_PORT=443
   SEMANTIC=auto
   ALLOWED_ORIGINS=https://nyora-api.duckdns.org
   RATE_LIMIT=60
   VITE_API_BASE=
   ```

   Replace `nyora-api.duckdns.org` with your DuckDNS hostname. `VITE_API_BASE` stays empty because Caddy serves the frontend and API on the same origin. If the Vercel frontend is used instead, set `ALLOWED_ORIGINS` to its exact HTTPS origin and build it with `VITE_API_BASE` set to this API hostname.
6. Start the services:

   ```sh
   docker compose --env-file .env -f deploy/docker-compose.yml up -d --build
   docker compose --env-file .env -f deploy/docker-compose.yml ps
   ```

   Caddy obtains and renews HTTPS certificates for the configured domain. Check the public API health endpoint:

   ```sh
   curl --fail https://nyora.example.org/api/health
   ```

   It should return `{"status":"ok"}`. Check startup errors with `docker compose --env-file .env -f deploy/docker-compose.yml logs backend`.

To build an image for both supported architectures and push it to a registry, create a Buildx builder and run:

```sh
docker buildx build --platform linux/amd64,linux/arm64 -f deploy/Dockerfile.backend -t YOUR_REGISTRY/nyora-backend:latest --push .
```

The frontend is a separate static image in the Compose setup. Buildx uses the same platform list for it if publishing multi-platform images. On a target VM, `docker compose build` builds for that VM's native architecture.

## B. Container host with under 1 GB RAM

Use a host that can run a standard OCI/Docker container and provides persistent storage or allows the data bundle to be fetched at startup. Set `SEMANTIC=off`. Keyword and passage FTS still work; semantic similarity matching is disabled. No API key is needed.

The data itself needs about 600 MB of disk. Reserve additional space for the container image, the local model bundled in the default backend image, and temporary space while a downloaded archive is checked. For a tightly limited host, build and publish an image without the embedding model, or choose a larger disk; do not expect the 600 MB data estimate to include the image.

1. Build and publish the backend container with the target host architecture.
2. Set `NYORA_DATA_URL` to an HTTPS URL for a zip that contains the data files and the generated `MANIFEST.json`. The service downloads and verifies it on startup if files are missing. Keep persistent storage mounted at `/data` when the host supports it.
3. Set `NYORA_DATA_DIR=/data`, `SEMANTIC=off`, `RATE_LIMIT=60`, and `ALLOWED_ORIGINS` to the exact static frontend origin. Do not expose port 8000 directly unless the host's ingress terminates HTTPS and forwards only the API path.
4. Deploy the static frontend to any free static host below. Set `VITE_API_BASE` to the HTTPS backend API origin and add the frontend origin to `ALLOWED_ORIGINS`.
5. Check `/api/health` and inspect the host logs after the first data download.

The backend requires writable space only for the first archive extraction and its read-only runtime data mount. If the host discards local files on restart, expect it to download the archive again.

## Static frontend hosts

The frontend build is `cd frontend && npm install && npm run build`. Set `VITE_API_BASE` at build time. Single-page route fallback files are included:

- Cloudflare Pages: `frontend/public/_redirects`
- Netlify: `frontend/netlify.toml` and `frontend/public/_redirects`
- Vercel: `frontend/vercel.json`
- GitHub Pages: `frontend/public/404.html`; set `VITE_BASE_PATH=/REPOSITORY/` while building a project site.

For a separately hosted frontend, `ALLOWED_ORIGINS` must list the exact scheme and host, for example `https://nyora.pages.dev`. Do not use `*` for a public deployment.
