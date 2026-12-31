import type { CollectionEntry } from 'astro:content';

type Contribution = CollectionEntry<'contributions'>;

export function isMerged({ data }: Contribution): boolean {
	return data.prMerged || data.status === 'Merged';
}

// Lower bounds for work outside the MDX log. The PyTorch links below are a
// selection from the same contributions, so they should only be counted once.
const additional = { pytorch: 7, inferenceReportsMergedByMaintainers: 2 };

export function upstreamStats(contributions: Contribution[]) {
	const accepted = contributions.filter(c =>
		isMerged(c) || c.data.status === 'Approved' || c.data.status === 'Upstream Recognised'
	).length;
	return {
		total: `${Math.floor(contributions.length / 10) * 10}+`,
		merged: `${Math.floor((accepted + additional.pytorch + additional.inferenceReportsMergedByMaintainers) / 10) * 10}+`,
		open: contributions.filter(c => !isMerged(c) && c.data.status === 'PR Open').length,
	};
}

export const upstreamProjects = 'vLLM, llm-d, LiteLLM, PyTorch, SGLang and NVIDIA Dynamo';

/** Homepage highlights. `id` is a file name in src/content/contributions. */
export const highlights = [
	{ id: 'nixl-2520', project: 'NVIDIA NIXL', problem: 'An integer overflow let a transfer reach memory nobody had registered.', change: 'Reject any run whose span overflows' },
	{ id: 'dynamo-18073', project: 'NVIDIA Dynamo', problem: 'One overloaded pool failed requests that a healthy pool could have served.', change: 'Per-request failover between pools' },
	{ id: 'llm-d-router-3641', project: 'llm-d router', problem: 'Monitoring showed a 99.7% error rate while every client got a 200.', change: 'Read the status from either legal header encoding' },
	{ id: 'llm-d-router-4331', project: 'llm-d router', problem: 'Traffic piled onto one replica for cache hits the engine could never serve.', change: 'Credit only whole engine blocks' },
	{ id: 'semantic-router-6808', project: 'vLLM Semantic Router', problem: 'Unsafe alternate answers got past the response guard.', change: 'Check every choice the client receives' },
	{ id: 'litellm-50898', project: 'LiteLLM', problem: 'A retried budget reset wiped spend that users had carried over.', change: 'Stamp each row so a retry skips finished users' },
];

/** Selected PyTorch contributions from 2019–20, before the write-ups on this site. */
export const earlier = [
	{
		project: 'PyTorch',
		text: 'TripletMarginLoss, NLLLoss and CrossEntropyLoss for the C++ frontend.',
		links: [
			{ label: '#27713', href: 'https://github.com/pytorch/pytorch/pull/27713' },
			{ label: '#29812', href: 'https://github.com/pytorch/pytorch/pull/29812' },
		],
	},
	{
		project: 'torchvision',
		text: 'Scriptable transforms for grayscale, center crop, five crop and ten crop.',
		links: [
			{ label: '#1505', href: 'https://github.com/pytorch/vision/pull/1505' },
			{ label: '#1615', href: 'https://github.com/pytorch/vision/pull/1615' },
		],
	},
	{
		project: 'PyTorch Ignite',
		text: 'Dice coefficient metric.',
		links: [{ label: '#680', href: 'https://github.com/pytorch/ignite/pull/680' }],
	},
];

/** Core inference-pipeline stages, each with a one-line note per piece of upstream work (merged or open). */
export const pipelineAreas: { name: string; items: { text: string; project: string }[] }[] = [
	{
		name: 'Gateway and API',
		items: [
			{ text: 'Pool failover on connect failure or overload', project: 'NVIDIA AI Dynamo' },
			{ text: 'Circuit breaking, stalled-round timeouts, Idempotency-Key', project: 'vLLM project' },
			{ text: 'Envoy ExtProc streaming; Claude Code and Codex on one gateway', project: 'vLLM project' },
			{ text: 'Response caching, budget resets, pass-through, Gemini Live realtime', project: 'LiteLLM' },
			{ text: 'Pod blacklist and empty error bodies', project: 'vLLM project' },
			{ text: 'Responses and completions fixes in the OpenAI API', project: 'vLLM, SGLang' },
		],
	},
	{
		name: 'Routing and scheduling',
		items: [
			{ text: 'Status header parsing, async broker, EPP data layer', project: 'llm-d' },
			{ text: 'Flow-control headroom', project: 'llm-d' },
			{ text: 'Responses through the EPP; sessions pinned to a DP rank', project: 'NVIDIA AI Dynamo' },
			{ text: 'Discovery workers for P/D routing', project: 'vLLM Router' },
			{ text: 'No retries on unreadable 4xx bodies', project: 'vLLM project' },
		],
	},
	{
		name: 'KV and prefix cache',
		items: [
			{ text: 'Prefix entries cut at the engine block, rolled back on gRPC failover, priced by tier', project: 'llm-d' },
			{ text: 'Prefix-cache reset without preemption', project: 'vLLM' },
			{ text: 'FlexKV layerwise loads and joint_lru eviction', project: 'SGLang' },
			{ text: 'Compressed tool outputs kept stable for the prompt cache', project: 'vLLM project' },
		],
	},
	{
		name: 'Disaggregated serving',
		items: [
			{ text: 'Prefill and decode kept on one rollout revision', project: 'llm-d' },
			{ text: 'Pipeline-parallel prefill for unified-memory PD', project: 'SGLang' },
			{ text: 'Overflow checks in memory registration', project: 'NVIDIA AI Dynamo' },
		],
	},
	{
		name: 'Engine and kernels',
		items: [
			{ text: 'Health checks on idle MoE DP ranks', project: 'vLLM' },
			{ text: 'Batch-invariant RMSNorm; hidden states after retraction; gRPC ownership fencing', project: 'SGLang' },
			{ text: 'Multimodal validation errors as 400s', project: 'NVIDIA AI Dynamo' },
			{ text: 'Streaming data race in the simulator', project: 'llm-d' },
		],
	},
	{
		name: 'Agents and safety',
		items: [
			{ text: 'Thunder Agent sessions resume on another pod', project: 'llm-d' },
			{ text: 'Response and tool-result guards; session memory across replicas', project: 'vLLM project' },
			{ text: 'Guardrails that must load at boot', project: 'LiteLLM' },
		],
	},
];
