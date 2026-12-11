import type { AxiosInstance, AxiosRequestConfig } from "axios";
import { api } from "./api";
import { body, payload, type ApiResponse } from "./core/envelope";

/**
 * Base class for feature HTTP clients.
 *
 * - `this.client` is a versioned axios instance (default: `api.v1.user`).
 *   Pass another one to target a different version/audience, or the
 *   request's own API on the server: `new ClubClient(runtime.api.v1.user)`.
 * - Errors are already `AppError`s (set up once in core/http-client.ts).
 *
 * Unwrapping rule (axios wraps the envelope, the envelope wraps the payload):
 *   this.client.get(...)   -> AxiosResponse   (res.data = envelope)
 *   this.body(...)         -> envelope        { success, message, data }
 *   this.payload(...)      -> payload         the `data` inside the envelope
 */
export abstract class BaseClient<
    TResult,
    TCreateDTO,
    TUpdateDTO = Partial<TCreateDTO>,
> {
    protected readonly client: AxiosInstance;

    constructor(
        protected readonly endpoint: string,
        client: AxiosInstance = api.v1.user,
    ) {
        this.client = client;
    }

    /* ------------------------------ unwrapping ------------------------------ */

    /** GET and return the envelope. */
    protected getBody<T>(url: string, config?: AxiosRequestConfig) {
        return body(this.client.get<ApiResponse<T>>(url, config));
    }

    /** GET and return the payload. */
    protected getPayload<T>(url: string, config?: AxiosRequestConfig) {
        return payload(this.client.get<ApiResponse<T>>(url, config));
    }

    /** POST and return the payload. */
    protected postPayload<T>(url: string, data?: unknown, config?: AxiosRequestConfig) {
        return payload(this.client.post<ApiResponse<T>>(url, data, config));
    }

    /** PATCH and return the payload. */
    protected patchPayload<T>(url: string, data?: unknown, config?: AxiosRequestConfig) {
        return payload(this.client.patch<ApiResponse<T>>(url, data, config));
    }

    /* ------------------------------ generic CRUD ----------------------------- */
    /*
     * Kept with their current return shapes because pages already read them
     * (posts uses getAll/getById/create/delete). Note they differ:
     *   getAll, create      -> payload
     *   get, getById, update -> envelope
     */

    /** @returns the envelope. */
    async get(url: string) {
        return body(this.client.get(url));
    }

    /** @returns the payload. */
    async getAll(params?: Record<string, unknown>): Promise<TResult[]> {
        return payload(this.client.get<ApiResponse<TResult[]>>(this.endpoint, { params }));
    }

    /** @returns the envelope (typed as TResult for existing callers). */
    async getById(id: string): Promise<TResult> {
        return body(this.client.get(`${this.endpoint}${id}`)) as Promise<TResult>;
    }

    /** Multipart create. @returns the payload. */
    async create(data: TCreateDTO): Promise<TResult> {
        return payload(
            this.client.post<ApiResponse<TResult>>(this.endpoint, data, {
                headers: { "Content-Type": "multipart/form-data" },
            }),
        );
    }

    /** @returns the envelope (typed as TResult for existing callers). */
    async update(id: string, data: TUpdateDTO): Promise<TResult> {
        return body(this.client.patch(`${this.endpoint}${id}`, data)) as Promise<TResult>;
    }

    async delete(id: string): Promise<void> {
        await this.client.delete(`${this.endpoint}${id}`);
    }
}
