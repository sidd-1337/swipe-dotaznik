// User & Auth
export interface User {
  id: string;
  email: string;
  full_name: string;
  role: "admin" | "psychologist";
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

// Questionnaire
export interface Questionnaire {
  id: string;
  owner_id: string;
  title: string;
  description: string | null;
  is_active: boolean;
  is_adaptive: boolean;
  max_questions: number | null;
  se_stop_threshold: number | null;
  allow_dk: boolean;
  dk_scoring: "credit" | "missing";
  cut_points: number[] | null;
  category_labels: string[] | null;
  ci_multiplier: number;
  share_token: string | null;
  question_count: number;
  session_count: number;
  created_at: string;
  updated_at: string;
}

// Question
export interface Question {
  id: string;
  questionnaire_id: string;
  text: string;
  order_index: number;
  score_yes: number;
  score_no: number;
  score_unknown: number;
  irt_model: "1PL" | "2PL" | "3PL";
  irt_difficulty: number;
  irt_discrimination: number;
  irt_guessing: number;
  is_active: boolean;
  alias: string | null;
  created_at: string;
}

// Form Field
export interface FormField {
  id: string;
  questionnaire_id: string;
  field_label: string;
  field_type: string;
  placeholder: string | null;
  is_required: boolean;
  options: Record<string, unknown> | null;
  order_index: number;
  alias: string | null;
}

// Respondent
export interface QuestionnairePublicInfo {
  title: string;
  description: string | null;
  form_fields: FormField[];
  allow_dk: boolean;
}

export interface StartSessionResponse {
  session_token: string;
  questionnaire_title: string;
  total_questions: number;
}

export interface NextQuestionResponse {
  question_id: string;
  text: string;
  question_number: number;
  total_questions: number | null;
  is_last: boolean;
  completed?: boolean;
}

// Answer
export interface AnswerSubmit {
  question_id: string;
  response: "yes" | "no" | "dk";
  swipe_distance: number | null;
  swipe_velocity: number | null;
  input_method: "swipe" | "button";
}

// Results
export interface SessionResult {
  session_id: string;
  started_at: string | null;
  completed_at: string | null;
  is_completed: boolean;
  theta: number;
  base_score: number;
  engagement_score: number;
  is_evaluable: boolean;
  is_simulated: boolean;
  n_meaningful_responses: number;
  total_assigned: number;
  answers_count: number;
  answers: AnswerResult[];
}

export interface AnswerResult {
  question_id: string;
  question_text: string;
  response: string;
  fuzzy_certainty: number | null;
  input_method: "swipe" | "button" | null;
  answered_at: string;
}

export interface ResultsSummary {
  total_sessions: number;
  completed_sessions: number;
  completion_rate: number;
  total_answers: number;
}

// Analytics
export interface HistogramBin {
  bin_start: number;
  bin_end: number;
  count: number;
}

export interface SummaryStats {
  mean: number;
  median: number;
  std: number;
  min: number;
  max: number;
  q1: number;
  q3: number;
}

export interface DescriptiveStats {
  n: number;
  score: SummaryStats;
  engagement_score: SummaryStats;
  theta: SummaryStats | null;
}

export interface ItemAnalysis {
  question_id: string;
  text: string;
  order: number;
  n_responses: number;
  yes_pct: number;
  no_pct: number;
  dk_pct: number;
  mean_certainty: number;
  difficulty_empirical: number;
  point_biserial: number;
  irt_difficulty: number;
  irt_discrimination: number;
}

export interface Reliability {
  method: "classical" | "irt";
  n_items: number;
  n_respondents: number;
  // classical (sekvenční / fixní forma)
  alpha: number | null;
  sem: number | null;
  // irt (adaptivní / cut-point)
  reliability?: number;
  empirical_reliability?: number;
  marginal_reliability?: number;
  mean_se?: number;
}

export interface ClassificationCategory {
  index: number;
  label: string;
  count: number;
  pct: number;
}

export interface Classification {
  n_respondents: number;
  categories: ClassificationCategory[];
}

export interface ICCCurve {
  question_id: string;
  text: string;
  order: number;
  a: number;
  b: number;
  c: number;
  probabilities: number[];
}

export interface ItemExposure {
  question_id: string;
  order: number;
  count: number;
  rate: number;
}

export interface IRTAnalysis {
  theta_range: number[];
  test_information: number[];
  standard_error: number[];
  icc_curves: ICCCurve[];
  item_exposure?: ItemExposure[];
}

export interface EngagementCorrelation {
  pearson_r: number | null;
  n: number;
  note?: string;
}

export interface SwipeBehavior {
  total_answers: number;
  overall: {
    avg_distance: number;
    avg_velocity: number;
    avg_certainty: number;
    std_distance: number;
    std_velocity: number;
    std_certainty: number;
  };
  by_response: Record<string, {
    count: number;
    avg_distance: number;
    avg_velocity: number;
    avg_certainty: number;
  }>;
}

export interface ThetaStep {
  step: number;
  mean_theta: number;
  std_theta: number;
  min_theta: number;
  max_theta: number;
  n: number;
}

export interface ResponsePattern {
  question_id: string;
  text: string;
  order: number;
  yes: number;
  no: number;
  dk: number;
  total: number;
}

export interface CompletionStats {
  total_sessions: number;
  completed: number;
  incomplete: number;
  completion_rate: number;
  avg_completion_time_seconds: number;
  median_completion_time_seconds: number;
  avg_dropout_step: number;
}

export interface Analytics {
  descriptive: DescriptiveStats | null;
  score_distribution: HistogramBin[];
  theta_distribution: HistogramBin[];
  item_analysis: ItemAnalysis[];
  reliability: Reliability | null;
  irt_analysis: IRTAnalysis | null;
  swipe_behavior: SwipeBehavior | null;
  theta_progression: ThetaStep[];
  response_patterns: ResponsePattern[];
  completion_stats: CompletionStats | null;
  engagement_correlation: EngagementCorrelation | null;
  is_adaptive: boolean;
  mode: "irt" | "classical";
  classification: Classification | null;
}
