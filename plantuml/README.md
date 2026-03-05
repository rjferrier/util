# PlantUML Cloud Run Service

This repository contains the infrastructure and code to deploy a PlantUML rendering service to Google Cloud Run. It accepts PlantUML source code (`.puml`) via an HTTP POST request and returns the rendered diagram as a PNG image.

## Deployed Service

- **URL:** `https://plantuml-aq5hycapva-nw.a.run.app`
- **Project:** `plantuml-489310`
- **Region:** `europe-west2`

### Authentication

By default, the service is **not** open to the public (`allow_unauthenticated = false`). You must pass a Google Cloud identity token in the `Authorization` header to invoke it.

You can get a token using the `gcloud` CLI:
```bash
TOKEN=$(gcloud auth print-identity-token)
```

*(If you want to make it public, change `allow_unauthenticated = true` in `terraform.tfvars` and re-run `make apply`.)*

## Usage

You can call the service using `curl`. There are two supported methods for passing your `.puml` content:

### Method 1: Raw Request Body (Recommended for single files)

Send the contents of the file directly in the body of the request:

```bash
curl -X POST \
  -H "Authorization: Bearer $(gcloud auth print-identity-token)" \
  -H "Content-Type: text/plain" \
  --data-binary @my-diagram.puml \
  https://plantuml-aq5hycapva-nw.a.run.app \
  -o my-diagram.png
```

### Method 2: Multipart File Upload (single file)

Upload the file as a multipart form-data field named `file`:

```bash
curl -X POST \
  -H "Authorization: Bearer $(gcloud auth print-identity-token)" \
  -F "file=@my-diagram.puml" \
  https://plantuml-aq5hycapva-nw.a.run.app \
  -o my-diagram.png
```

### Method 3: Multipart Upload with `!include` Dependencies

If your main `.puml` file uses `!include` to reference other files, upload
them all as additional multipart fields (any field name works). They will be
written into the same temporary directory as the main file so that PlantUML
resolves the includes correctly.

For example, given `diagram.puml`:
```
@startuml
!include styles.puml
Alice -> Bob: Hello
@enduml
```

and `styles.puml`:
```
skinparam backgroundColor #EEEBDC
```

Call the service with:
```bash
curl -X POST \
  -H "Authorization: Bearer $(gcloud auth print-identity-token)" \
  -F "file=@diagram.puml" \
  -F "include=@styles.puml" \
  https://plantuml-aq5hycapva-nw.a.run.app \
  -o my-diagram.png
```

Multiple supporting files can be supplied by repeating `-F`:
```bash
  -F "include=@styles.puml" \
  -F "include=@components.puml" \
```


### Checking Service Health

You can hit the health check or landing page endpoints:

**Health Check:**
```bash
curl -H "Authorization: Bearer $(gcloud auth print-identity-token)" \
     https://plantuml-aq5hycapva-nw.a.run.app/health
```

**Index/Info:**
```bash
curl -H "Authorization: Bearer $(gcloud auth print-identity-token)" \
     https://plantuml-aq5hycapva-nw.a.run.app/
```

## Deployment

To deploy updates, use `make`:

```bash
# First-time deployment (provisions registry, builds image, deploys service)
make

# Build and push a new Docker image, force a new Cloud Run revision
make build

# Force a new Cloud Run revision from the existing image (no rebuild)
make redeploy

# Apply Terraform changes only (e.g., changing memory limits)
make apply

# Print the service URL
make url
```

### Files overview

- `Dockerfile` / `app.py`: The Flask HTTP wrapper around the official `plantuml/plantuml` Java container.
- `main.tf` / `variables.tf` / `outputs.tf`: Terraform definitions for Artifact Registry and Cloud Run.
- `Makefile`: Orchestrates the Terraform commands and Cloud Build push.
