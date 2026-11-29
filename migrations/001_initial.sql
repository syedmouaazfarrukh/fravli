CREATE TABLE IF NOT EXISTS product.sessions (
 id uuid PRIMARY KEY, secret_hash text UNIQUE NOT NULL, csrf text NOT NULL,
 expires_at timestamptz NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS product.assets (
 id uuid PRIMARY KEY, owner_id uuid NOT NULL REFERENCES product.sessions(id), filename text NOT NULL,
 source_key text NOT NULL, status text NOT NULL DEFAULT 'uploaded', metadata jsonb NOT NULL DEFAULT '{}',
 deleted boolean NOT NULL DEFAULT false, cleanup_pending boolean NOT NULL DEFAULT false,
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS product.reviews (
 id uuid PRIMARY KEY, owner_id uuid NOT NULL REFERENCES product.sessions(id), asset_id uuid NOT NULL REFERENCES product.assets(id),
 profile_id text NOT NULL, status text NOT NULL DEFAULT 'queued', stage text NOT NULL DEFAULT 'queued',
 mode text NOT NULL, coverage jsonb NOT NULL, prepared jsonb NOT NULL DEFAULT '{}', issues jsonb NOT NULL DEFAULT '[]',
 usage jsonb NOT NULL DEFAULT '{}', error text, version integer NOT NULL DEFAULT 0,
 idempotency_key text NOT NULL, created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(owner_id, idempotency_key)
);
CREATE TABLE IF NOT EXISTS product.outbox (
 id bigserial PRIMARY KEY, review_id uuid NOT NULL REFERENCES product.reviews(id), command jsonb NOT NULL,
 delivered boolean NOT NULL DEFAULT false, attempts integer NOT NULL DEFAULT 0,
 next_attempt timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS product_outbox_pending ON product.outbox(next_attempt) WHERE NOT delivered;
CREATE TABLE IF NOT EXISTS workflow.jobs (
 id uuid PRIMARY KEY, asset_id uuid NOT NULL, owner_id uuid NOT NULL, profile_id text NOT NULL,
 input jsonb NOT NULL, prepared jsonb NOT NULL DEFAULT '{}', issues jsonb NOT NULL DEFAULT '[]',
 usage jsonb NOT NULL DEFAULT '{}', status text NOT NULL DEFAULT 'queued', stage text NOT NULL DEFAULT 'queued',
 error text, version integer NOT NULL DEFAULT 0, created_at timestamptz NOT NULL DEFAULT now(),
 deadline timestamptz NOT NULL DEFAULT now() + interval '15 minutes'
);
CREATE TABLE IF NOT EXISTS workflow.stages (
 id uuid PRIMARY KEY, job_id uuid NOT NULL REFERENCES workflow.jobs(id), kind text NOT NULL,
 status text NOT NULL DEFAULT 'queued', fence integer NOT NULL DEFAULT 0, worker text,
 lease_until timestamptz, attempts integer NOT NULL DEFAULT 0, result jsonb,
 created_at timestamptz NOT NULL DEFAULT now(), UNIQUE(job_id,kind)
);
CREATE INDEX IF NOT EXISTS workflow_claim ON workflow.stages(kind,status,lease_until);
CREATE TABLE IF NOT EXISTS workflow.outbox (
 id bigserial PRIMARY KEY, job_id uuid NOT NULL REFERENCES workflow.jobs(id), version integer NOT NULL,
 payload jsonb NOT NULL, delivered boolean NOT NULL DEFAULT false, attempts integer NOT NULL DEFAULT 0,
 next_attempt timestamptz NOT NULL DEFAULT now(), UNIQUE(job_id,version)
);
CREATE TABLE IF NOT EXISTS workflow.calls (
 call_id text PRIMARY KEY, job_id uuid NOT NULL REFERENCES workflow.jobs(id), stage_id uuid NOT NULL,
 fence integer NOT NULL, reserved_usd numeric NOT NULL, status text NOT NULL DEFAULT 'reserved',
 usage jsonb NOT NULL DEFAULT '{}', result jsonb, created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE product.reviews ADD COLUMN IF NOT EXISTS cancel_pending boolean NOT NULL DEFAULT false;
