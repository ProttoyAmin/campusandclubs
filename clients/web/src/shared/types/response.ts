export interface APIError {
    errors: {
        message: string;
        code: string;
        param?: string
    }[]

}

export interface APIResponse {
    detail: string;
}