/**
 * The backend wraps every response body in an envelope:
 *
 *     { success, message, data }          (core.response.ApiResponse)
 *
 * and axios wraps the HTTP response around that body, so a raw call gives
 *
 *     axiosResponse.data       -> the envelope
 *     axiosResponse.data.data  -> the payload
 *
 * These helpers make that explicit so nobody has to count `.data`s:
 *   - `body(res)`    the envelope (axios unwrapped once)
 *   - `payload(res)` the payload  (axios AND the envelope unwrapped)
 */
import type { AxiosResponse } from "axios";

export interface ApiResponse<T = unknown> {
    success: boolean;
    message?: string;
    data?: T;
    pagination?: {
        page: number;
        total: number;
    };
}

/** An envelope whose `data` is always present (successful responses). */
export type ApiEnvelope<T> = {
    success: boolean;
    message: string;
    data: T;
};

/** Error body from core.exceptions.api_exception_handler. */
export interface ServerError {
    errors: {
        message: string;
        code: string;
        param: string;
    }[];
}

/** axios response -> envelope. */
export async function body<T>(res: AxiosResponse<T> | Promise<AxiosResponse<T>>): Promise<T> {
    return (await res).data;
}

/** axios response -> envelope -> payload. */
export async function payload<T>(
    res: AxiosResponse<ApiResponse<T>> | Promise<AxiosResponse<ApiResponse<T>>>,
): Promise<T> {
    return (await res).data.data as T;
}

/**
 * Not every endpoint is enveloped yet: many DRF views still return
 * `Response(serializer.data)` (bare) or a paginated `{count, next, results}`.
 * This tells the two apart.
 */
export function isEnvelope<T = unknown>(value: unknown): value is ApiEnvelope<T> {
    return (
        typeof value === "object" &&
        value !== null &&
        typeof (value as { success?: unknown }).success === "boolean" &&
        "data" in value
    );
}

/** A response body -> its payload, whether or not the endpoint envelopes it. */
export function unwrapBody<T>(value: ApiResponse<T> | T): T {
    return (isEnvelope<T>(value) ? value.data : value) as T;
}

/**
 * axios response -> payload, for ANY endpoint (enveloped or bare).
 * Prefer this in new code: it keeps working when a view moves to ApiResponse.
 */
export async function data<T>(res: AxiosResponse<unknown> | Promise<AxiosResponse<unknown>>): Promise<T> {
    return unwrapBody<T>((await res).data as T);
}

/** envelope -> payload, for code that already holds the envelope. */
export function unwrap<T>(envelope: ApiResponse<T> | ApiEnvelope<T>): T {
    return envelope.data as T;
}
