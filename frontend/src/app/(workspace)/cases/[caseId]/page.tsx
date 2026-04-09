import { CaseDetailWorkspace } from "@/components/cases/case-detail-workspace";
import { getServerCaseDetail } from "@/services/server/monitoring-service";

export default async function CaseDetailPage({
  params
}: {
  params: { caseId: string };
}) {
  const caseDetail = await getServerCaseDetail(params.caseId);

  return <CaseDetailWorkspace caseId={params.caseId} initialCase={caseDetail} />;
}
