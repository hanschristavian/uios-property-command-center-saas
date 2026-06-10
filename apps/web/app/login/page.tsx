import { LoginForm } from "../../components/LoginForm";
import { PageHeader } from "../../components/PageHeader";
import { PasswordRecoveryPanel } from "../../components/PasswordRecoveryPanel";

export default function LoginPage() {
  return (
    <div className="grid gap-5">
      <PageHeader title="Masuk" description="Masuk dengan email/password membuat sesi di server dan cookie HttpOnly. Dev header tetap hanya untuk local." />
      <div className="grid gap-5 xl:grid-cols-2">
        <LoginForm />
        <PasswordRecoveryPanel />
      </div>
    </div>
  );
}
