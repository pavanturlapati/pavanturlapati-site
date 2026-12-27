import { getProjects } from "./content";

// Only public destinations belong here. Private work is described in place.
export const projects = [
  ["AI-Powered Jira Test Runner", "Automation", "An agent follows plain-English Jira tests in a browser and records screenshots at each step.", "jira-computer-use-test-runner", "openai-computeruse"],
  ["Science8 Study Companion", "Education", "A private study space with lessons, quizzes and a tutor. Parents can see what students have practised.", "science8-study-companion"],
  ["Interview Studio", "Productivity", "A résumé and job description become a set of interview questions grouped by difficulty."],
  ["Chess56", "Chess & games", "Players can study positions, play games, analyse moves and solve puzzles with progress saved across devices."],
  ["Face Greeter", "Automation", "A webcam triggers a spoken greeting suited to the time of day. Recognition runs in the browser.", "face-greeter", "face-greeter"],
  ["Academic Bowl", "Education", "Students choose a subject and round length, then review explanations and sources for each answer."],
  ["Grade 8 Math & Enhanced Algebra Honors", "Education", "A series of study apps with unit tests, worked figures and algebra quizzes aligned to the school curriculum."],
  ["Status Presenter", "Productivity", "Turns written team updates into a spoken briefing covering progress and blockers."],
  ["Wildgrove", "Chess & games", "Three or four players share a browser and take turns attacking, guarding and healing their creatures."],
  ["Bobo and the Thirsty Flower", "Creative", "A short animated film about a little robot caring for a flower.", "bobo-and-the-thirsty-flower"],
  ["The Little Robot and the Lost Star", "Creative", "A behind-the-scenes look at making a short robot adventure.", "little-robot-and-the-lost-star"],
  ["Weekly Mashup", "Automation", "An automated weekly bulletin covering AI, restaurant technology and testing.", "weekly-mashup"],
  ["Daddy Is on the Way", "Automation", "CarPlay and iPhone Shortcuts tell my family through our Echo when I reach the office and how long the drive home might take.", "daddy-is-on-the-way"],
];

export async function getPortfolio() {
  const entries = await getProjects();
  const cards = projects.filter(p => !p[3] || entries.some(e=>e.id===p[3]));
  for (const entry of entries) {
    if (!cards.some(p=>p[3]===entry.id)) cards.push([entry.data.title,"Other",entry.data.description,entry.id]);
  }
  return cards;
}
