"use client";

import { useState } from "react";
import { loginWithPassword, verifyMfaLogin } from "../lib/api";

export function LoginForm() {
  const [email, setEmail] = useState("manager@example.test");
  const [password, setPassword] = useState("");
  const [mfaChallengeToken, setMfaChallengeToken] = useState("");
  const [mfaCode, setMfaCode] = useState("");
  const [recoveryCode, setRecoveryCode] = useState("");
  const [state, setState] = useState("Auth produksi memakai cookie HttpOnly. Dev header hanya untuk local/dev.");

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setState("Masuk...");
    const response = await loginWithPassword(email, password);
    if (response.blocked) {
      setState(`Diblokir: ${response.blockedReason || "login_failed"}`);
      return;
    }
    if (response.data?.mfa_required && typeof response.data.mfa_challenge_token === "string") {
      setMfaChallengeToken(response.data.mfa_challenge_token);
      setState("MFA wajib. Masukkan kode authenticator atau recovery code. Token session mentah tidak ditampilkan.");
      return;
    }
    setState("Berhasil masuk. Cookie session bersifat HttpOnly; cek sesi aktif di halaman Sesi Akun.");
  }

  async function submitMfa(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setState("Memverifikasi MFA...");
    const response = await verifyMfaLogin(mfaChallengeToken, mfaCode, recoveryCode);
    if (response.blocked) {
      setState(`Diblokir: ${response.blockedReason || "mfa_failed"}`);
      return;
    }
    setMfaChallengeToken("");
    setMfaCode("");
    setRecoveryCode("");
    setState("Berhasil masuk dengan MFA. Cookie session bersifat HttpOnly; cek sesi aktif di halaman Sesi Akun.");
  }

  return (
    <div className="max-w-md rounded-md border border-line bg-white p-5 shadow-panel">
      <form onSubmit={submit}>
      <div className="grid gap-3">
        <label className="grid gap-1 text-sm font-medium text-ink">
          Email
          <input value={email} onChange={(event) => setEmail(event.target.value)} type="email" className="h-10 rounded-md border border-line bg-mist px-3 text-sm" />
        </label>
        <label className="grid gap-1 text-sm font-medium text-ink">
          Password
          <input value={password} onChange={(event) => setPassword(event.target.value)} type="password" className="h-10 rounded-md border border-line bg-mist px-3 text-sm" />
        </label>
        <button type="submit" className="rounded-md border border-teal bg-teal px-4 py-2 text-sm font-semibold text-white">
          Masuk
        </button>
      </div>
      </form>
      {mfaChallengeToken ? (
        <form onSubmit={submitMfa} className="mt-4 grid gap-3 border-t border-line pt-4">
          <div className="text-xs font-semibold uppercase text-graphite">Tantangan MFA</div>
          <label className="grid gap-1 text-sm font-medium text-ink">
            Kode Authenticator
            <input value={mfaCode} onChange={(event) => setMfaCode(event.target.value)} inputMode="numeric" className="h-10 rounded-md border border-line bg-mist px-3 text-sm" />
          </label>
          <label className="grid gap-1 text-sm font-medium text-ink">
            Recovery Code
            <input value={recoveryCode} onChange={(event) => setRecoveryCode(event.target.value)} className="h-10 rounded-md border border-line bg-mist px-3 text-sm" />
          </label>
          <button type="submit" className="rounded-md border border-ink bg-ink px-4 py-2 text-sm font-semibold text-white">
            Verifikasi MFA
          </button>
        </form>
      ) : null}
      <div className="mt-3 text-sm text-graphite">{state}</div>
    </div>
  );
}
