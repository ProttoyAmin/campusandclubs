import type { AxiosInstance } from "axios";
import { api } from "./api";

/**
 * Base class for clients of the auth endpoints (sign in/up, codes, password
 * reset, session). Uses `api.v1.auth`: same credentials as signed-in calls,
 * but a 401 there is an expected answer, not a lost session.
 * Errors are already `AppError`s.
 */
export abstract class BaseAuthClient {
    protected readonly client: AxiosInstance;

    constructor(
        protected readonly endpoint: string,
        client: AxiosInstance = api.v1.auth,
    ) {
        this.client = client;
    }
}
