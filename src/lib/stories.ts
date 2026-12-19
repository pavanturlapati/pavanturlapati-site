import { getCollection, type CollectionEntry } from "astro:content";

async function publishedBySeries(series: "perfectly-human" | "standalone") {
  const stories = await getCollection("stories", ({ data }) => !data.draft && data.series === series);
  return stories.sort((a,b) => a.data.number - b.data.number);
}

// Preserve the existing Perfectly Human collection and all episode URLs.
export const publishedStories = () => publishedBySeries("perfectly-human");
export const publishedStandaloneStories = () => publishedBySeries("standalone");

export const storyUrl = (story: CollectionEntry<"stories">) =>
  story.data.series === "standalone"
    ? `/stories/${story.id}/`
    : `/stories/perfectly-human/${story.id}/`;
