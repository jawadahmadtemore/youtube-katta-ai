import { cn } from "@/lib/utils";
export default function SeoScore({ score }: { score: number }) {
  const color = score >= 80 ? "text-green-600" : score >= 50 ? "text-yellow-600" : "text-red-600";
  return (
    <div className="flex items-center gap-3">
      <div className={cn("flex h-14 w-14 items-center justify-center rounded-full border-4 font-bold", score >= 80 ? "border-green-500" : score >= 50 ? "border-yellow-500" : "border-red-500")}>
        <span className={color}>{score}</span>
      </div>
      <div><p className="font-medium">SEO score</p><p className="text-sm text-muted-foreground">{score >= 80 ? "Excellent — ready to publish" : score >= 50 ? "Good — fix the suggestions below" : "Needs work before publishing"}</p></div>
    </div>
  );
}
