import { Outlet } from "react-router-dom";
import { usePageHeader } from "@/shared/hooks/use-page-header";
import { Card } from "design/components/ui/card";
import CategoryTabs from "@/features/notifications/components/category-tabs";
import MarkAllReadButton from "@/features/notifications/components/mark-all-read-button";
import BottomBar from "@/components/bottom-bar";
import Create from "@/components/create";


const NotificationLayout = () => {
    const pageHeader = usePageHeader()

    return (
        <>
            <section className="flex flex-col gap-4 max-w-3xl justify-around mx-auto">
                <div className="">
                    {pageHeader.actions ?? (
                        <div className="flex flex-col gap-3 px-4 md:px-0">
                            <div className="flex items-center justify-between">
                                <h1 className="text-2xl font-bold">Notifications</h1>
                                <MarkAllReadButton />
                            </div>
                            <CategoryTabs />
                        </div>
                    )}
                </div>
                <Card className="w-full border-none rounded-none md:border md:rounded-xl bg-background overflow-x-hidden gap-0 overflow-y-auto min-h-[calc(100vh-5rem)] max-h-[calc(100vh-5rem)] scrollbar-none p-0 shadow-2xl shadow-muted">
                    <Outlet />
                </Card>
                <div className="md:hidden fixed bottom-0 w-full z-50 h-10 bg-background">
                    <BottomBar />
                </div>
                <div className="absolute bottom-14 right-5 md:right-20">
                    <Create />
                </div>
            </section>
        </>
    )
}

export default NotificationLayout