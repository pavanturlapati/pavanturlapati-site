import { getCollection, type CollectionEntry } from "astro:content";

export async function publishedStories() {
  const stories = await getCollection("stories", ({ data }) => !data.draft);
  return stories.sort((a,b) => a.data.number - b.data.number);
}

export const storyUrl = (story: CollectionEntry<"stories">) =>
  `/stories/perfectly-human/${story.id}/`;
