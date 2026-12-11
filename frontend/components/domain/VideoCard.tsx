import { Upload } from "@/lib/types";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { formatDate } from "@/lib/utils";
import { Play } from "lucide-react";

export default function VideoCard({ upload }: { upload: Upload }) {
  return (
    <Card>
      <CardContent className="p-4 flex items-start gap-3">
        <div className="h-16 w-28 shrink-0 rounded bg-muted flex items-center justify-center"><Play className="h-6 w-6 text-muted-foreground" /></div>
        <div className="min-w-0">
          <p className="font-medium line-clamp-2">{upload.title}</p>
          <p className="text-xs text-muted-foreground mt-1">{formatDate(upload.created_at)}{upload.youtube_video_id ? ` · youtube.com/watch?v=${upload.youtube_video_id}` : ""}</p>
          <Badge variant={upload.status === "published" ? "success" : upload.status === "failed" ? "destructive" : "secondary"} className="mt-2">{upload.status}</Badge>
        </div>
      </CardContent>
    </Card>
  );
}
