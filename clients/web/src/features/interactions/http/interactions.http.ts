import { BaseClient, endpoints } from "@/settings/api";
import type { AxiosResponse, AxiosInstance } from "axios";


class InteractionHttp extends BaseClient<any, any, any> {
    constructor(client?: AxiosInstance) {
    super(endpoints.v1.interactions.base, client);
  }

    public async commentReplies(comment_id: string) {
        const res = await this.client.get(`${this.endpoint}comments/${comment_id}/replies/`);
        return res.data;
    }

    async likePost(data: any): Promise<AxiosResponse> {
        const response = await this.client.post(`${this.endpoint}like/`, data);
        return response;
    }
}

export const interactionClient = new InteractionHttp()