import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { club } from "../services/clubs";


export const useApplications = (clubId: string, enabled = true) => {
    return useQuery({
        queryKey: ["applications", clubId],
        queryFn: () => club.application.applications(clubId),
        enabled: enabled && Boolean(clubId)
    });
};

export const useApplicationBulkActions = (clubId: string) => {
  const queryClient = useQueryClient();
    const bulkApplicationsApprove = useMutation({
        mutationFn: (application_ids: string[]) => club.application.bulkApplicationsApprove(clubId, application_ids),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ["applications", clubId] });
        },
    });

    const bulkApplicationsReject = useMutation({
        mutationFn: (application_ids: string[]) => club.application.bulkApplicationsReject(clubId, application_ids),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ["applications", clubId] });
        },
    });

    return { bulkApplicationsApprove, bulkApplicationsReject };
}

export const useApplication = (clubId: string) => {
  const queryClient = useQueryClient();
    const application = (applicationId: string) => useQuery({
        queryKey: ["application", clubId, applicationId],
        queryFn: () => club.application.application(clubId, applicationId),
    });

    const approve = (applicationID: string) => useMutation({
        mutationFn: () => club.application.approve(clubId, applicationID),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ["applications", clubId] });
        },
    });

    const reject = (applicationID: string) => useMutation({
        mutationFn: () => club.application.reject(clubId, applicationID),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ["applications", clubId] });
        },
    });

    const applicationForms = useQuery({
        queryKey: ["application_forms", clubId],
        queryFn: () => club.application.application_forms(clubId),
    });

    const createApplicationForm = () => useMutation({
        mutationFn: (data: any) => club.application.create_application_form(clubId, data),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ["application_forms", clubId] });
        },
    });

    return { application, approve, reject, applicationForms, createApplicationForm };
};
