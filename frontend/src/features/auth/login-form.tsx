"use client";

import { useMutation } from "@tanstack/react-query";
import Link from "next/link";

import { AuthField, AuthForm } from "@/features/auth/auth-form";
import { changeSession } from "@/features/auth/session";
import { loginMutation } from "@/lib/api/generated/@tanstack/react-query.gen";

export function LoginForm() {
  const login = useMutation({
    ...loginMutation(),
    onSuccess: () => changeSession("/contacts"),
  });

  return (
    <AuthForm
      title="Sign in"
      submitLabel="Sign in"
      isPending={login.isPending || login.isSuccess}
      error={login.error}
      onSubmit={(form) =>
        login.mutate({
          body: { email: String(form.get("email")), password: String(form.get("password")) },
        })
      }
      footer={
        <>
          New here?{" "}
          <Link href="/register" className="text-foreground underline underline-offset-4">
            Create an account
          </Link>
        </>
      }
    >
      <AuthField name="email" label="Email" type="email" autoComplete="username" maxLength={320} />
      <AuthField
        name="password"
        label="Password"
        type="password"
        autoComplete="current-password"
        maxLength={128}
      />
    </AuthForm>
  );
}
