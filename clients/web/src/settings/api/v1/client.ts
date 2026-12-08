import { config } from "@/settings/app";
import type { AxiosError, AxiosInstance } from "axios";
import axios from "axios";
import { reportAxiosFailure } from "@/shared/lib/app-failure";

declare module "axios" {
  export interface AxiosRequestConfig {
    _retry?: boolean;
  }
}

export class V1Client {
  private static instance: V1Client;
  public client: AxiosInstance;
  private isRefreshing = false;
  private refreshSubscribers: ((success: boolean) => void)[] = [];

  private constructor() {
    this.client = axios.create({
      baseURL: typeof window === "undefined" ? config.api.v1.serverBaseUrl : config.api.v1.baseUrl,
      withCredentials: true,
      xsrfCookieName: "csrftoken",
      xsrfHeaderName: "X-CSRFToken",
    });

    this.client.interceptors.request.use(async (reqConfig) => {
      if (!this.hasCsrfCookie()) {
        await this.ensureCsrfCookie();
      }
      return reqConfig;
    });

    this.client.interceptors.response.use(
      (response) => {
        return response;
      },
      async (error: AxiosError) => {
        reportAxiosFailure(error);
        const originalRequest = error.config;
        if (
          error.response?.status === 401 &&
          originalRequest &&
          !originalRequest._retry
        ) {
          if (this.isRefreshing) {
            return new Promise((resolve, reject) => {
              this.refreshSubscribers.push((success: boolean) => {
                if (success) {
                  resolve(this.client(originalRequest));
                } else {
                  reject(error);
                }
              });
            });
          }

          originalRequest._retry = true;
          this.isRefreshing = true;

          try {
            // Call the refresh endpoint directly
            await axios.post(
              `${config.api.v1.baseUrl}${config.api.v1.account.base}refresh/`,
              {},
              {
                withCredentials: true,
                xsrfCookieName: "csrftoken",
                xsrfHeaderName: "X-CSRFToken",
              },
            );

            this.refreshSubscribers.forEach((cb) => cb(true));
            this.refreshSubscribers = [];

            return this.client(originalRequest);
          } catch (refreshError) {
            reportAxiosFailure(refreshError);
            this.refreshSubscribers.forEach((cb) => cb(false));
            this.refreshSubscribers = [];

            // Dispatch event to clear auth state
            // window.dispatchEvent(new Event("auth:logout"));

            return Promise.reject(refreshError);
          } finally {
            this.isRefreshing = false;
          }
        }
        return Promise.reject(error);
      },
    );
  }

  private ensureCsrfCookie(): Promise<void> {
    if (!this.csrfBootstrap) {
      this.csrfBootstrap = axios
        .get(`${config.api.v1.baseUrl}_allauth/browser/v1/config`, {
          withCredentials: true,
        })
        .then(() => {
          this.csrfBootstrap = null;
        });
    }
    return this.csrfBootstrap;
  }

  private hasCsrfCookie(): boolean {
    // No document on the server (SSR loaders only make anonymous GETs, which
    // need no CSRF token).
    if (typeof document === "undefined") return true;
    return document.cookie.split("; ").some((c) => c.startsWith("csrftoken="));
  }

  private csrfBootstrap: Promise<void> | null = null;

  public static getInstance(): V1Client {
    if (!V1Client.instance) {
      V1Client.instance = new V1Client();
    }
    return V1Client.instance;
  }
}

export const v1Client = V1Client.getInstance();
