/**
 * Frontend smoke test: lib/utils + pipeline stage ordering.
 * Run: cd frontend && npm test
 * Real frontend layout (verified): `cn` lives in frontend/lib/utils.ts
 * and PIPELINE_STAGES lives in frontend/lib/types.ts as an array of
 * { stage, label, description } objects, using the PipelineStage enum:
 * IDEA, RESEARCH, SCRIPT, STORYBOARD, VOICEOVER, VISUALS, EDITING,
 * THUMBNAIL, SEO, UPLOAD, PUBLISH_APPROVAL, PUBLISHED.
 */
import { cn, formatNumber } from "../lib/utils";
import { PIPELINE_STAGES, PipelineStage } from "../lib/types";

describe("lib/utils", () => {
  it("cn joins class names and ignores falsy values", () => {
    expect(cn("a", false && "b", "c")).toBe("a c");
    expect(cn("btn", undefined, "active")).toContain("btn");
  });

  it("formatNumber abbreviates thousands and millions", () => {
    expect(formatNumber(999)).toBe("999");
    expect(formatNumber(1500)).toBe("1.5K");
    expect(formatNumber(2_500_000)).toBe("2.5M");
  });
});

describe("pipeline stage ordering", () => {
  const stages = PIPELINE_STAGES.map((s) => s.stage);

  it("starts with IDEA and ends with PUBLISHED", () => {
    expect(stages[0]).toBe(PipelineStage.IDEA);
    expect(stages[stages.length - 1]).toBe(PipelineStage.PUBLISHED);
  });

  it("keeps upload before publish approval and published", () => {
    expect(stages.indexOf(PipelineStage.UPLOAD)).toBeLessThan(
      stages.indexOf(PipelineStage.PUBLISH_APPROVAL),
    );
    expect(stages.indexOf(PipelineStage.PUBLISH_APPROVAL)).toBeLessThan(
      stages.indexOf(PipelineStage.PUBLISHED),
    );
  });

  it("includes every stage exactly once, in order", () => {
    expect(stages).toEqual([
      PipelineStage.IDEA,
      PipelineStage.RESEARCH,
      PipelineStage.SCRIPT,
      PipelineStage.STORYBOARD,
      PipelineStage.VOICEOVER,
      PipelineStage.VISUALS,
      PipelineStage.EDITING,
      PipelineStage.THUMBNAIL,
      PipelineStage.SEO,
      PipelineStage.UPLOAD,
      PipelineStage.PUBLISH_APPROVAL,
      PipelineStage.PUBLISHED,
    ]);
  });
});
