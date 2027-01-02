// How the website asks the questions in backend/applicant/. The answers are checked there.

export type Question = {
  text: string;
  hint?: string;
  type?: "text" | "long" | "date" | "number" | "yes-no" | "job-types";
  optional?: boolean;
};

export const JOB_TYPES = [
  { value: "sommarjobb", label: "Sommarjobb och säsongsjobb" },
  { value: "extrajobb", label: "Extrajobb vid behov" },
  { value: "deltid", label: "Deltid" },
  { value: "vikariat", label: "Vikariat och andra tidsbegränsade jobb" },
];

export const SEARCH_QUESTIONS: Record<string, Question> = {
  municipalities: {
    text: "Vilka kommuner kan du jobba i?",
    hint: "Skriv den du helst vill ha först, till exempel Sundsvall, Timrå.",
  },
  job_types: { text: "Vad söker du?", type: "job-types" },
  available_from: { text: "Från vilket datum kan du jobba?", type: "date" },
  available_to: { text: "Till vilket datum?", type: "date", optional: true },
  working_times: {
    text: "Vilka dagar och tider kan du jobba?",
    hint: "Till exempel: alla dagar, men helst inte nätter.",
  },
  hours_per_week: { text: "Hur många timmar i veckan?", type: "number", optional: true },
  is_adult: { text: "Har du fyllt 18?", type: "yes-no" },
  preferred_jobs: { text: "Vilken typ av jobb vill du helst ha?", type: "long" },
  unwanted_jobs: {
    text: "Vad vill eller kan du inte jobba med?",
    hint: "Är du öppen för allt skriver du: inget särskilt.",
    type: "long",
  },
  priorities: {
    text: "Vad är viktigast för dig i ett jobb?",
    hint: "Det viktigaste först, till exempel: rätt bransch, lön, nära hemmet.",
    type: "long",
    optional: true,
  },
  dream_job: { text: "Vad vill du jobba med efter studierna?", optional: true },
  likes_and_dislikes: {
    text: "Vad har du tyckt om och inte tyckt om på tidigare jobb eller i skolan?",
    hint: "Till exempel: Gillade att hjälpa kunder, tyckte inte om att sitta still.",
    type: "long",
    optional: true,
  },
  driving_licenses: {
    text: "Vilket körkort har du?",
    hint: "Till exempel B. Saknar du körkort skriver du: nej.",
  },
  has_car: { text: "Har du tillgång till bil?", type: "yes-no" },
  studies: { text: "Vad pluggar du?" },
  graduation: { text: "När är du klar med studierna?", hint: "Till exempel juni 2028." },
  languages: { text: "Vilka språk talar du?", hint: "Till exempel svenska, engelska." },
};

export const CONTACT_QUESTIONS: Record<string, Question> = {
  name: { text: "Vad heter du?" },
  email: { text: "Vilken e-postadress har du?" },
  phone: {
    text: "Vilket telefonnummer har du?",
    hint: "Till exempel 070-123 45 67.",
    optional: true,
  },
};

export const BACKGROUND_QUESTIONS: Record<string, Question> = {
  education: {
    text: "Vilka utbildningar går du eller har du gått?",
    hint: "Till exempel: Systemvetenskap, Mittuniversitetet, 2025-2028.",
    type: "long",
  },
  other_experience: {
    text: "Vad har du gjort utanför jobb och skola?",
    hint: "Till exempel: tränat ett barnlag, varit barnvakt eller byggt en hemsida.",
    type: "long",
    optional: true,
  },
  skills: {
    text: "Vad kan du?",
    hint: "Till exempel program, programspråk, verktyg eller maskiner.",
    type: "long",
    optional: true,
  },
  certificates: {
    text: "Har du några kurser, intyg, diplom eller priser?",
    hint: "Till exempel HLR eller truckkort.",
    type: "long",
    optional: true,
  },
  strengths: {
    text: "Vad är du bra på?",
    hint: "Ge gärna ett exempel: Jag är noggrann. Jag skötte kassan i vår förening i två år.",
    type: "long",
    optional: true,
  },
};
