import { Tabs, TabsContent, TabsList, TabsTrigger } from "design/components/ui/tabs";
import { FollowRequestsList } from "./follow-requests-list";
import { SentRequestsList } from "./sent-requests-list";

/** Received / Sent follow requests (the Requests page). */
export function FollowRequestsTabs() {
  return (
    <Tabs defaultValue="received" className="w-full">
      <TabsList variant="line" className="w-full">
        <TabsTrigger value="received">Received</TabsTrigger>
        <TabsTrigger value="sent">Sent</TabsTrigger>
      </TabsList>
      <TabsContent value="received" className="pt-3"><FollowRequestsList /></TabsContent>
      <TabsContent value="sent" className="pt-3"><SentRequestsList /></TabsContent>
    </Tabs>
  );
}

export default FollowRequestsTabs;
