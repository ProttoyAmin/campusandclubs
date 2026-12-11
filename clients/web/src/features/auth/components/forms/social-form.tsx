// components/SocialLoginForms.tsx — rendered once, e.g. in your root auth layout
import { routes } from "@/settings/routes";
import { config } from "@/settings/app";

const PROVIDERS = ["google", "facebook", "github"] as const;

export function SocialLoginForms() {
  return (
    <>
      {PROVIDERS.map((provider) => (
        <form
          key={provider}
          id={`social-login-form-${provider}`}
          method="POST"
          action={config.api.url("v1", config.api.endpoints.v1.allauth.providerRedirect, "browser")}
          style={{ display: "none" }}
        >
          <input type="hidden" name="provider" value={provider} />
          <input type="hidden" name="process" value="login" />
          <input
            type="hidden"
            name="callback_url"
            value={`${config.app.origin}${routes.auth.public.social_callback}`}
          />
          <input type="hidden" name="csrfmiddlewaretoken" value="" />
        </form>
      ))}
    </>
  );
}