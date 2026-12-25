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
		merged: `${accepted + additional.pytorch + additional.inferenceReportsMergedByMaintainers}+`,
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
