// Sources for the Weekly Mashup. Section order here is the order in the edition.
// Verify any new feed with curl before adding it (some sites return 403/HTML).
//
// catchupDays: for slow feeds (monthly releases). The item is still included
// when it is newer than this, and is flagged so the edition says it is a
// catch-up item rather than this week's news.
// keywords: optional relevance filter, matched against title and snippet.

export const sections = ["AI", "Testing", "Tools", "Leadership", "QSR"];

export const sources = [
  // AI
  { name: "OpenAI", url: "https://openai.com/news/rss.xml", section: "AI" },
  { name: "Google AI", url: "https://blog.google/technology/ai/rss/", section: "AI" },
  { name: "Simon Willison", url: "https://simonwillison.net/atom/everything/", section: "AI" },
  {
    name: "TechCrunch AI",
    url: "https://www.techcrunch.com/category/artificial-intelligence/feed/",
    section: "AI",
  },
  {
    name: "Hacker News",
    url: "https://hnrss.org/frontpage?points=300",
    section: "AI",
    keywords: [
      "ai",
      "llm",
      "gpt",
      "claude",
      "gemini",
      "openai",
      "anthropic",
      "agent",
      "model",
      "testing",
      "playwright",
      "selenium",
      "qa",
    ],
  },

  // QSR
  { name: "Restaurant Dive", url: "https://www.restaurantdive.com/feeds/news/", section: "QSR" },
  { name: "Nation's Restaurant News", url: "https://www.nrn.com/rss.xml", section: "QSR" },
  {
    name: "Modern Restaurant Management",
    url: "https://www.modernrestaurantmanagement.com/feed/",
    section: "QSR",
  },

  // Testing and engineering
  { name: "Martin Fowler", url: "https://martinfowler.com/feed.atom", section: "Testing" },
  ...[
    ["Pavan T Music", "Personal", "https://www.youtube.com/feeds/videos.xml?channel_id=UCFU8YEWra4gVVKbsffQLWqw"],
    ["Postman", "Tools", "https://blog.postman.com/feed/"],
    ["GitHub AI", "AI", "https://github.blog/ai-and-ml/feed/"],
    ["Hugging Face", "AI", "https://huggingface.co/blog/feed.xml"],
    ["AWS ML", "AI", "https://aws.amazon.com/blogs/machine-learning/feed/"],
    ["Google Testing", "Testing", "https://testing.googleblog.com/feeds/posts/default"],
    ["GitHub Engineering", "Leadership", "https://github.blog/engineering/feed/"],
    ["Thoughtworks", "Leadership", "https://www.thoughtworks.com/rss/insights.xml"],
    ["Microsoft DevBlogs", "Leadership", "https://devblogs.microsoft.com/devops/feed/"],
    ["Netflix TechBlog", "Leadership", "https://netflixtechblog.com/feed"],
    ["QSR Magazine", "QSR", "https://www.qsrmagazine.com/feed/"],
    ["Restaurant Technology News", "QSR", "https://restauranttechnologynews.com/feed/"],
  ].map(([name,section,url]) => ({ name, section, url })),
  ...Object.entries({
    Maestro: "mobile-dev-inc/Maestro", Playwright: "microsoft/playwright",
    "Postman Newman": "postmanlabs/newman", Selenium: "SeleniumHQ/selenium",
    Cypress: "cypress-io/cypress", Appium: "appium/appium", k6: "grafana/k6",
    Bruno: "usebruno/bruno", "REST Assured": "rest-assured/rest-assured",
    Gatling: "gatling/gatling", "GitHub CLI": "cli/cli", Codex: "openai/codex",
    "Claude Code": "anthropics/claude-code",
  }).map(([name,repo]) => ({
    name, section: "Tools", release: true, url: "https://github.com/" + repo + "/releases.atom",
  })),
];
