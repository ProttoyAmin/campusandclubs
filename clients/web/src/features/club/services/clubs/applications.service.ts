
import { applicationClient, type ApplicationReviewPayload } from "../../http/applications.http";


export class ClubApplicationsService {
    private applicationClient = applicationClient;
    constructor() { }

    /** The first 100 applications (the list endpoint is paginated now). */
    async applications(clubId: string, status?: string) {
        const response = await this.applicationClient.list(clubId, status);
        const data = response.data as unknown;
        // Older backends returned a plain array.
        return Array.isArray(data) ? (data as typeof response.data.results) : response.data.results;
    }

    async application(clubId: string, applicationID: string) {
        const response = await this.applicationClient.fetchApplication(clubId, applicationID);
        return response.data;
    }

    async approve(clubId: string, applicationID: string) {
        const response = await this.applicationClient.approveApplication(clubId, applicationID);
        return response.data;
    }

    /** Approve, interview or reject many applications at once. */
    async review(clubId: string, data: ApplicationReviewPayload) {
        const response = await this.applicationClient.review(clubId, data);
        return response.data;
    }

    async bulkApplicationsApprove(clubId: string, application_ids: string[]) {
        const response = await this.applicationClient.bulkApplicationsApprove(clubId, application_ids);
        return response.data;
    }

    async bulkApplicationsReject(clubId: string, application_ids: string[]) {
        const response = await this.applicationClient.bulkApplicationsReject(clubId, application_ids);
        return response.data;
    }

    async reject(clubId: string, applicationID: string) {
        const response = await this.applicationClient.rejectApplication(clubId, applicationID);
        return response.data;
    }

    async application_forms(clubId: string) {
        const response = await this.applicationClient.getApplicationForms(clubId);
        return response.data;
    }

    async create_application_form(clubId: string, data: any) {
        const response = await this.applicationClient.createApplicationForm(clubId, data);
        return response.data;
    }

}


export const clubApplicationsService = new ClubApplicationsService();
