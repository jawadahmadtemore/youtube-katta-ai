import Link from "next/link";
import { Project } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { formatDate } from "@/lib/utils";

export default function ProjectCard({ project }: { project: Project }) {
  return (
    <Link href={`/projects/${project.id}`}>
      <Card className="hover:shadow-md transition-shadow h-full">
        <CardHeader><CardTitle className="text-base line-clamp-2">{project.title}</CardTitle>
          <p className="text-sm text-muted-foreground">{project.channel_name || "No channel"} · {formatDate(project.created_at)}</p></CardHeader>
        <CardContent className="space-y-3">
          <div className="flex gap-2"><Badge variant="secondary">{project.status.replace("_", " ")}</Badge><Badge variant="outline">{project.stage.replace("_", " ")}</Badge></div>
          <Progress value={project.progress} />
          <p className="text-xs text-muted-foreground">{project.progress}% complete · {project.topic}</p>
        </CardContent>
      </Card>
    </Link>
  );
}
