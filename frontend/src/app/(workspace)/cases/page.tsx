import { CasesWorkspace } from "@/components/cases/cases-workspace";
import { getServerCases } from "@/services/server/monitoring-service";

export default async function CasesPage() {
  const cases = await getServerCases("page=1&page_size=20&sort_by=created_at&sort_order=desc");
  return <CasesWorkspace initialCases={cases} />;
}
