export type Role = "participant" | "jury" | "admin";

export interface User {
  id: string;
  name: string;
  email: string;
  phone: string | null;
  role: Role;
}

export interface Event {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  start_date: string;
  end_date: string;
  is_active: boolean;
  access_code?: string;
}

export interface Topic {
  id: string;
  event_id: string;
  name: string;
  slug: string;
  description: string | null;
  is_active: boolean;
}

export interface Assignment {
  id: string;
  event_id: string;
  participant_id: string;
  topic: Topic;
}

export interface Project {
  id: string;
  event_id: string;
  user_id: string;
  title: string;
  description: string;
  repository_url: string | null;
  demo_url: string | null;
}

export interface Evaluation {
  id: string;
  project_id: string;
  jury_id: string;
  criterion_one_score: string;
  criterion_two_score: string;
  criterion_three_score: string;
  criterion_four_score: string;
  total_score: string;
  updated_at: string;
}

export interface MyProject extends Project {
  evaluations: Evaluation[];
}

export interface Winner {
  category: string;
  emoji: string;
  description: string;
  score: string | null;
  project: Project | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}
