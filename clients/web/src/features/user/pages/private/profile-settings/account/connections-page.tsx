import React from 'react';
import { useGoogleLogin } from '@react-oauth/google';
import NavigateButtons from '@/shared/components/navigate-buttons';
import { usePageHeader } from '@/shared/hooks/use-page-header';
import { Button } from 'design/components/ui/button';
import { Spinner } from 'design/components/ui/spinner';
import { toast } from 'design/components/ui/toast';
import { useAuthConfig } from '@/features/auth/mutations';
import { useSession } from '@/features/auth/hooks';
import { errorMessage } from '@/features/auth/components/otp/otp-verification';
import { useConnectedProviders } from '@/features/user/hooks/settings.hooks';
import { useConnectProviderMutation, useDisconnectProviderMutation } from '@/features/user/mutations/settings';
import { useReauthentication } from '@/features/user/components/security/reauthentication';

const showError = (error: unknown) =>
    toast.add({ type: "error", description: errorMessage(error as Error) ?? "Something went wrong." });

/**
 * Connected accounts. The providers come from accounts/config/ (what the
 * backend has set up, e.g. Google); the linked ones from provider/manage/.
 * Google connects with the same popup (auth-code) flow as signing in.
 */
const ConnectionsPage = () => {
    const pageHeader = usePageHeader();
    const { data: config, isLoading: configLoading } = useAuthConfig();
    const { data: connected = [], isLoading } = useConnectedProviders();
    const { data: session } = useSession();
    const hasPassword = session?.data.user?.has_usable_password ?? true;
    const reauth = useReauthentication();
    const connect = useConnectProviderMutation();
    const disconnect = useDisconnectProviderMutation();

    React.useEffect(() => {
        const id = pageHeader.push(
            <div className="flex items-center gap-4">
                <NavigateButtons hideForward />
                <h1 className="text-lg font-semibold">Connected accounts</h1>
            </div>
        );
        return () => {
            pageHeader.pop(id)
        };
    }, [pageHeader.push, pageHeader.pop]);

    const google = useGoogleLogin({
        flow: "auth-code",
        ux_mode: "popup",
        onSuccess: ({ code }) =>
            reauth
                .run(() => connect.mutateAsync({ provider: "google", code }))
                .then((rows) => rows && toast.add({ type: "success", description: "Google account connected." }))
                .catch(showError),
        onError: () => toast.add({ type: "error", description: "Google didn't finish connecting. Try again." }),
    });

    const providers = config?.socialaccount.providers ?? [];
    // The only way in for an account without a password: keep at least one.
    const lastSignIn = !hasPassword && connected.length <= 1;

    if (configLoading || isLoading) return <Spinner className="mx-auto" />;

    return (
        <div className="space-y-6">
            {reauth.dialog}
            <p className="text-sm text-muted-foreground">
                Sign in with these accounts instead of your password.
            </p>
            {providers.length === 0 && (
                <p className="text-sm text-muted-foreground">No sign-in providers are set up yet.</p>
            )}
            {providers.map((provider) => {
                const linked = connected.filter((c) => c.provider === provider.id);
                return (
                    <section key={provider.id} className="space-y-3">
                        <div className="flex items-center justify-between gap-3">
                            <h2 className="font-semibold text-md flex flex-col">
                                {provider.name}
                                <span className="text-sm font-normal text-muted-foreground">
                                    {linked.length ? `${linked.length} connected` : "Not connected"}
                                </span>
                            </h2>
                            {provider.id === "google" && (
                                <Button variant="outline" disabled={connect.isPending} onClick={() => google()}>
                                    {connect.isPending && <Spinner data-icon="inline-start" />}
                                    {linked.length ? "Connect another" : "Connect"}
                                </Button>
                            )}
                        </div>
                        {linked.map((account) => (
                            <div key={account.id} className="flex items-center justify-between gap-3 rounded-lg border p-3">
                                <span className="truncate text-sm">{account.display}</span>
                                <Button
                                    variant="ghost"
                                    className="text-destructive"
                                    disabled={lastSignIn || disconnect.isPending}
                                    title={lastSignIn ? "Set a password first: this is how you sign in." : undefined}
                                    onClick={() =>
                                        reauth
                                            .run(() => disconnect.mutateAsync({ provider: account.provider, uid: account.uid }))
                                            .then((rows) => rows && toast.add({ type: "success", description: "Disconnected." }))
                                            .catch(showError)
                                    }
                                >
                                    Disconnect
                                </Button>
                            </div>
                        ))}
                    </section>
                );
            })}
            {lastSignIn && (
                <p className="text-xs text-muted-foreground">
                    Your account has no password, so Google is how you sign in. Set a password on Password &amp; Security to disconnect it.
                </p>
            )}
        </div>
    );
};

export default ConnectionsPage;
