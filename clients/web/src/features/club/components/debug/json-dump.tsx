/**
 * Temporary raw output for the plain admin pages: what a query or mutation
 * returned (or the error body), via JSON.stringify. Replace with real UI later.
 */
type Dumpable = {
    status: string;
    data?: unknown;
    error?: unknown;
};

const errorBody = (error: unknown) => {
    if (!error) return null;
    const e = error as { response?: { status?: number; data?: unknown }; message?: string };
    return e.response ? { status: e.response.status, body: e.response.data } : e.message ?? String(error);
};

/** Status, data and error of a react-query query or mutation. */
export const dump = (q: Dumpable) => ({ status: q.status, error: errorBody(q.error), data: q.data ?? null });

const JsonDump = ({ label, value }: { label: string; value: unknown }) => (
    <details open className="p-2">
        <summary className="cursor-pointer font-mono text-xs">{label}</summary>
        <pre className="whitespace-pre-wrap break-all text-xs p-2 border rounded-md">
            {JSON.stringify(value, null, 2)}
        </pre>
    </details>
);

export default JsonDump;
