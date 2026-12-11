import { api, endpoints } from "@/settings/api";

type UploadProfilePictureDTO = {
    file: File
    role: string
    target_type: string
    object_id: string
}

export async function pingMedia() {
    return await api.v1.user.get(endpoints.v1.media.base)
}

export async function uploadProfilePicture(data: UploadProfilePictureDTO) {
    try {
        return await api.v1.user.post(endpoints.v1.media.base, data, {
            headers: {
                "Content-Type": "multipart/form-data",
            },
        })
    } catch (error) {
        throw error
    }
}