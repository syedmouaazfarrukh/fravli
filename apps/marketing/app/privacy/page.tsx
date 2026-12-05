import type { Metadata } from "next";
import { ShieldCheck } from "lucide-react";
export const metadata: Metadata = { title: "Privacy & control" };
export default function Privacy() {
  return (
    <main id="main" className="document-page privacy-page container">
      <div className="document-intro">
        <p className="eyebrow">YOUR FOOTAGE, CLEAR BOUNDARIES</p>
        <h1>Privacy & control.</h1>
        <p>
          Fravli is an early prototype that can run locally or as a hosted demo.
          This page describes the application’s behavior; the
          operator of your deployment controls its infrastructure and
          configuration.
        </p>
      </div>
      <div className="privacy-notice">
        <ShieldCheck size={24} aria-hidden="true" />
        <p>
          Check the review profile in the studio before uploading. A local
          application can still send evidence to an external AI provider when
          live processing is configured.
        </p>
      </div>
      <div className="prose">
        <section>
          <h2>What the application stores</h2>
          <p>
            When you submit a review, the application stores your video,
            generated evidence, job metadata and review results in the
            deployment’s private storage. These files are not published on this
            marketing site.
          </p>
          <p>
            The first preview uses a browser session cookie to control access to
            your reviews. It is not an account or a cross-device library.
            Clearing that cookie can remove your ability to access the review
            from the studio; it does not itself erase stored files.
          </p>
        </section>
        <section>
          <h2>Fixture and live processing</h2>
          <p>
            The default fixture profile uses deterministic demo data and makes
            no external AI call. Demo findings do not describe defects detected
            in your uploaded video.
          </p>
          <p>
            If the operator configures a live profile, selected frames or other
            evidence supported by that profile are sent to its configured model
            provider. The studio must disclose that destination before
            submission. The provider’s terms and data handling apply to that
            processing. Local hosting alone is not a guarantee of local
            inference.
          </p>
        </section>
        <section>
          <h2>Your Anthropic connection</h2>
          <p>
            When enabled by the operator, Settings lets you enter your own
            Anthropic API key. It is sent to this deployment and held in the AI
            service’s memory for your browser session, for up to eight hours.
            It is not saved in browser storage, the application database or
            backups, and is never returned to the browser. Disconnecting,
            replacing the connection or restarting the AI service removes access
            to the saved key. A request already sent to Anthropic may still
            complete and incur charges.
          </p>
          <p>
            Saving a key does not test it or start an AI request. Starting a live
            review sends sampled frames and any available transcript to Anthropic
            and bills your Anthropic account. Fravli’s review spending limit is
            separate from that account’s credit balance. The hosting operator
            controls the server that handles the key; use only a deployment you
            trust. Direct Anthropic review does not analyze audio directly.
          </p>
        </section>
        <section>
          <h2>Retention and deletion</h2>
          <p>
            Deleting an upload immediately revokes access to its video and
            reviews and requests cancellation of running work. Physical media
            cleanup runs in the background and retries if storage is temporarily
            unavailable. Cancellation alone does not delete media. A provider
            request already dispatched may still complete.
          </p>
          <p>
            By default, uploaded media expires seven days after upload. The
            operator can configure this interval. The running application revokes
            access to expired uploads and queues their video, playback copy and
            evidence for cleanup; downtime or storage failures can delay physical
            removal.
          </p>
          <p>
            Media deletion is not a complete database erasure. Job metadata,
            filenames, issue descriptions and deletion records (tombstones) are
            retained in this preview. Operators are responsible for database
            retention, backups, logs and any provider-side retention. Deleting
            local media cannot undo processing at an external provider.
          </p>
        </section>
        <section>
          <h2>Cookies and this website</h2>
          <p>
            The marketing site has no advertising pixels, analytics scripts,
            newsletter form or account tracking. Its assets are served by the
            same deployment. The studio uses a session cookie for review
            ownership and may save interface preferences in your browser.
          </p>
          <p>
            The hosting operator may retain technical access and error logs.
            Avoid putting confidential information into filenames or error
            reports. External links, including GitHub, have their own privacy
            practices.
          </p>
        </section>
        <section>
          <h2>Before sharing sensitive footage</h2>
          <p>
            Confirm the deployment operator, configured provider and retention
            policy with the person hosting your instance. Only upload material
            you are authorized to process. The public repository describes the
            implementation and its current limitations.
          </p>
          <a href="https://github.com/syedmouaazfarrukh/fravli">
            View the project documentation
          </a>
        </section>
      </div>
    </main>
  );
}
