// src/pages/PrivacyPolicy.tsx
import { Zap } from "lucide-react";
import "@/styles/tos.css";

export default function PrivacyPolicy() {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-6 relative overflow-hidden">
      {/* Background */}
      <div className="fixed inset-0 -z-10 bg-[#0b0d12]">
        <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] bg-purple-600/10 blur-[120px] rounded-full" />
        <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] bg-blue-600/10 blur-[120px] rounded-full" />
      </div>

      <div className="futuristic-card relative z-10 max-w-4xl w-full p-6 md:p-10 space-y-10">
        {/* Header */}
        <header className="flex items-center gap-3">
          <div className="p-2 bg-purple-500/20 rounded-lg">
            <Zap size={20} className="text-purple-400 fill-purple-400" />
          </div>
          <h1 className="glow font-bold text-3xl tracking-tight text-white">
            Privacy Policy & Terms of Service
          </h1>
        </header>

        {/* Privacy Policy */}
        <section className="space-y-6 text-sm text-white/85 leading-relaxed">
          <p className="text-white/60">
            <strong>Effective Date:</strong> December 23, 2025
          </p>

          <p>
            RexAI (“we,” “our,” or “us”) respects your privacy and is committed to
            protecting it. This Privacy Policy explains how we collect, use,
            process, store, and safeguard information when you use our website,
            applications, or services (collectively, the “Service”).
          </p>

          <Section title="1. Information We Collect">
            <ul className="list-disc pl-5 space-y-2">
              <li>
                Information you voluntarily provide, including messages,
                prompts, files, or other content
              </li>
              <li>Email address or username for identification and support</li>
              <li>
                Automatically collected data such as IP address, browser type,
                and usage logs
              </li>
            </ul>
          </Section>

          <Section title="2. Google OAuth & Calendar Access">
            <p>
              If you connect your Google account, RexAI may access limited Google
              user data with your explicit consent, including your email address
              and Google Calendar events (titles, dates, times, and metadata).
            </p>
            <p className="mt-2 text-white/70">
              RexAI does not access Gmail content, contacts, Google Drive files,
              or other Google services beyond the scopes you authorize.
            </p>
          </Section>

          <Section title="3. AI Processing (AWS Bedrock)">
            <p>
              User-provided information may be processed using Amazon Web
              Services (AWS) Bedrock to provide intelligent, context-aware
              features.
            </p>
            <ul className="list-disc pl-5 space-y-2 mt-2">
              <li>Data is processed only to deliver user-requested features</li>
              <li>Data is not used for advertising or profiling</li>
              <li>RexAI does not train proprietary models using user data</li>
            </ul>
          </Section>

          <Section title="4. Data Retention & Security">
            <p>
              OAuth tokens and related data are stored securely using encrypted
              storage. Data is retained only as long as necessary to provide the
              Service. You may revoke Google access at any time via your Google
              Account settings.
            </p>
          </Section>

          <Section title="5. Sharing of Information">
            <p>
              RexAI does not sell or monetize personal or Google user data.
              Information is shared only with trusted infrastructure providers
              (such as AWS) or when legally required.
            </p>
          </Section>
        </section>

        {/* Divider */}
        <div className="h-px bg-white/10" />

        {/* Terms of Service */}
        <section className="space-y-6 text-sm text-white/85 leading-relaxed">
          <h2 className="text-white font-bold text-2xl tracking-tight">
            Terms of Service
          </h2>

          <Section title="1. Acceptance of Terms">
            <p>
              By accessing or using RexAI, you agree to be bound by these Terms of
              Service. If you do not agree, you may not use the Service.
            </p>
          </Section>

          <Section title="2. Description of Service">
            <p>
              RexAI is an experimental AI-powered service that may change,
              improve, or be discontinued at any time without notice.
            </p>
          </Section>

          <Section title="3. No Warranties">
            <p>
              The Service is provided “as is” and “as available.” RexAI makes no
              guarantees regarding accuracy, reliability, or availability. AI
              outputs may be incomplete, incorrect, or misleading.
            </p>
          </Section>

          <Section title="4. User Responsibilities">
            <ul className="list-disc pl-5 space-y-2">
              <li>You will not misuse or abuse the Service</li>
              <li>You will not rely on RexAI for medical, legal, or financial decisions</li>
              <li>You are responsible for how you use the outputs</li>
            </ul>
          </Section>

          <Section title="5. Limitation of Liability">
            <p>
              To the maximum extent permitted by law, RexAI shall not be liable
              for any indirect, incidental, or consequential damages arising
              from use of the Service.
            </p>
          </Section>

          <Section title="6. Termination">
            <p>
              RexAI reserves the right to suspend or terminate access to the
              Service at any time for abuse, misuse, or security concerns.
            </p>
          </Section>
        </section>

        {/* Contact */}
        <section className="pt-4 text-sm text-white/70">
          <strong className="text-white">Contact</strong>
          <p className="mt-2">
            Website:{" "}
            <a
              href="https://www.rexdorchester.com"
              className="text-purple-400 hover:underline"
            >
              https://www.rexdorchester.com
            </a>
            <br />
            Email:{" "}
            <a
              href="mailto:rex.dorchester@proton.me"
              className="text-purple-400 hover:underline"
            >
              rex.dorchester@proton.me
            </a>
          </p>
        </section>
      </div>

      {/* Footer */}
      <footer className="mt-8 opacity-30 text-[10px] tracking-[0.25em] uppercase text-white">
        © {new Date().getFullYear()} Rexford Dorchester
      </footer>
    </div>
  );
}

/* Small helper for consistent sections */
function Section({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <section>
      <h3 className="text-white font-semibold text-base mb-2">{title}</h3>
      {children}
    </section>
  );
}
