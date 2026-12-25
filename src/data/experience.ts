export type Role = {
	period: string;
	company: string;
	role: string;
	current?: boolean;
	/** One or two sentences for the homepage. */
	brief: string;
	summary: string;
	metrics?: { value: string; label: string }[];
	highlights: { text: string; href?: string; linkLabel?: string }[];
	stack: string[];
};

export const experience: Role[] = [
	{
		period: 'Aug 2026 – Present',
		company: 'PhysicsWallah',
		role: 'Staff AI Engineer',
		current: true,
		brief: 'Lead agentic grading of handwritten UPSC answers at 500K pages a month. 10K students rated it 4.6 out of 5. LLM costs are down 33% across products with quality held.',
		summary: 'I lead AI engineering for grading and lecture products at one of India’s largest education platforms.',
		metrics: [
			{ value: '500K', label: 'Answer-sheet pages graded a month' },
			{ value: '4.6/5', label: 'Rating from 10K students' },
			{ value: '33%', label: 'Lower LLM cost, quality held' },
		],
		highlights: [
			{ text: 'Lead agentic grading of handwritten UPSC answers. I own the architecture: OCR, rubric scoring, fact checks and the evals that decide what ships.' },
			{ text: 'Cut LLM costs 33% across products with response caching, inference tuning and model selection.' },
			{ text: 'Launched a lecture pipeline that turns each video into structured notes, practice questions and categorized clips.' },
		],
		stack: ['LLMs', 'Agentic AI', 'OCR', 'RAG', 'LLM evals', 'Python'],
	},
	{
		period: 'Jun 2025 – May 2026',
		company: 'Innovaccer',
		role: 'Lead AI Engineer',
		brief: 'Designed an agentic text-to-SQL copilot over patient data, used by 300+ analysts at 20+ healthcare organizations. Led a team of four.',
		summary: 'Led text-to-SQL and document AI for a healthcare data platform.',
		metrics: [
			{ value: '300+', label: 'Analysts at 20+ healthcare orgs' },
			{ value: '70%', label: 'Fewer requests to SQL teams' },
			{ value: '30K', label: 'Medical documents a day' },
		],
		highlights: [
			{ text: 'Designed the text-to-SQL copilot end to end: schema retrieval, query generation, SQL validation before execution, access control and PHI handling.' },
			{ text: 'Built an OCR and LLM pipeline that processes 30K medical documents a day and replaced manual extraction.' },
			{ text: 'Raised RAG answer correctness 25% on a 1,000-query eval through retrieval tuning, prompting and grounding.' },
			{ text: 'Led four engineers. Parallel tracks, design reviews and shared GenAI patterns cut time to production 30%.' },
		],
		stack: ['LLMs', 'Text-to-SQL', 'LangGraph', 'RAG', 'Langfuse', 'Python', 'SQL'],
	},
	{
		period: 'Jun 2023 – May 2025',
		company: 'Paytm',
		role: 'Senior Data Scientist',
		brief: 'Built real-time card fraud detection that cut chargebacks 45%, and multimodal merchant KYC that made onboarding three times faster.',
		summary: 'Machine learning and LLM systems for payments and travel, on millions of transactions.',
		metrics: [
			{ value: '45%', label: 'Fewer chargebacks' },
			{ value: '80%', label: 'Fraud captured in the top 0.1% decile' },
			{ value: '3x', label: 'Faster merchant onboarding' },
		],
		highlights: [
			{ text: 'Built real-time credit and debit card fraud detection that protects $2M of GMV a year.' },
			{ text: 'Built multimodal LLM merchant KYC that reads documents and storefront photos with over 95% accuracy and 75% less manual effort.' },
			{ text: 'Predicted whether a waitlisted train ticket would confirm, shown to users at booking time.' },
			{ text: 'Built flight pricing models that adjust fares to demand and availability.' },
		],
		stack: ['PyTorch', 'Multimodal LLMs', 'PySpark', 'Airflow', 'Triton', 'Kubernetes', 'AWS'],
	},
	{
		period: 'Apr 2022 – May 2023',
		company: 'Meesho',
		role: 'Data Scientist II',
		brief: 'Owned the catalog compliance platform that blocks prohibited listings before they go live. Built transformer-based search retrieval.',
		summary: 'Deep learning for trust, safety and search on one of India’s largest e-commerce marketplaces.',
		metrics: [
			{ value: '95%+', label: 'Accuracy on prohibited listings' },
			{ value: '6%', label: 'Engagement lift from search retrieval' },
		],
		highlights: [
			{ text: 'Built the compliance platform that finds illegal and prohibited listings across the catalog and blocks new ones before they go live.' },
			{ text: 'Added a feedback loop of user signals and human review that keeps improving the models.' },
			{ text: 'Built a transformer-based search retrieval service that improved how well products match what shoppers search for.' },
		],
		stack: ['PySpark', 'Databricks', 'TensorFlow', 'PyTorch', 'Transformers', 'Milvus'],
	},
	{
		period: 'Aug 2019 – Mar 2022',
		company: 'Amazon',
		role: 'Data Scientist',
		brief: 'Built transformer-based review moderation that cut moderation time 90%, and standardized sizes for 1M products in Italy and Spain.',
		summary: 'Machine learning and NLP for the product catalog in the US, Italy and Spain marketplaces.',
		metrics: [
			{ value: '90%', label: 'Less moderation time' },
			{ value: '25M', label: 'Catalog items under review moderation' },
			{ value: '10%', label: 'Sales lift from size standardization' },
		],
		highlights: [
			{ text: 'Built a transformer-based system that separates on-topic from off-topic reviews for each product.' },
			{ text: 'Standardized sizes for 1M products on Amazon Italy and Spain with text and image models, for cases where the description, attributes and photos disagree.' },
		],
		stack: ['SageMaker', 'PyTorch', 'Hugging Face', 'Python', 'SQL', 'AWS'],
	},
];

export const founder: Role = {
	period: '2025 – 2026',
	company: 'MarketLane AI',
	role: 'Founder · in parallel',
	brief: '',
	summary: 'A real-time market intelligence platform for technical analysts and swing traders. I built it and run it.',
	metrics: [
		{ value: '90%', label: 'Hit rate on top setups' },
		{ value: '$4.5', label: 'Per 1,000-symbol scan' },
	],
	highlights: [
		{ text: 'Built the stock-scan pipeline and rebuilt it three times, from one cached LLM call to a verified multi-stage pipeline.', href: '/projects/marketlane-ai/', linkLabel: 'Case study' },
		{ text: 'Built a research channel that answers market questions with cited evidence from SEC filings, XBRL facts and market data.', href: '/projects/marketlane-research-rag/', linkLabel: 'Case study' },
		{ text: 'Run all of the ops: queue-driven workers on AWS, Vertex AI and Cloud Run on GCP, PostgreSQL with pgvector, tracing, alerting, SLOs, and a ledger that ties every model call to a dollar figure.' },
	],
	stack: ['Claude', 'Gemini multimodal', 'FastAPI', 'PostgreSQL + pgvector', 'AWS', 'GCP', 'Langfuse', 'OpenTelemetry'],
};
