import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';

const isoDate = z.string().regex(/^\d{4}-\d{2}-\d{2}$/, 'Expected YYYY-MM-DD');
const link = z.object({ label: z.string(), href: z.union([z.string().url(), z.string().startsWith('/')]) });

const projects = defineCollection({
	loader: glob({ pattern: '**/*.mdx', base: './src/content/projects' }),
	schema: z.object({
		/** Project name, used on cards and as the page eyebrow when a headline exists. */
		title: z.string(),
		/** Optional write-up headline. Rendered as the page h1 instead of the title. */
		headline: z.string().optional(),
		description: z.string(),
		lede: z.string().optional(),
		year: z.number().int(),
		updated: isoDate.optional(),
		order: z.number().int(),
		kind: z.enum(['Product', 'Research', 'Infrastructure', 'Technical blog']),
		stack: z.array(z.string()).default([]),
		outcome: z.string().optional(),
		/** Headline result and one-line summary shown on project cards. */
		metric: z.object({ value: z.string(), label: z.string() }).optional(),
		cardSummary: z.string().optional(),
		links: z.array(link).default([]),
		draft: z.boolean().default(false),
		/** Built and linkable, but left out of the project listings (companion pages). */
		listed: z.boolean().default(true),
	}),
});

const contributions = defineCollection({
	loader: glob({ pattern: '**/*.mdx', base: './src/content/contributions' }),
	schema: z.object({
		title: z.string(),
		description: z.string(),
		lede: z.string().optional(),
		project: z.string(),
		repository: z.string(),
		repositoryUrl: z.string().url(),
		issueNumber: z.string(),
		contributionType: z.string(),
		technicalArea: z.string(),
		status: z.enum(['Investigating', 'Reproduced', 'Implementation', 'PR Open', 'Approved', 'Upstream Recognised', 'Merged', 'Closed']),
		/** Overrides `status` to Merged everywhere it is displayed. */
		prMerged: z.boolean().default(false),
		date: isoDate,
		complexity: z.enum(['Simple', 'Medium', 'Hard']),
		/** Severity and user-facing impact of the fix, 0-15. Feeds the ranking score in src/data/contribution-score.ts. */
		impact: z.number().int().min(0).max(15),
		issueUrl: z.string().url().optional(),
		prUrl: z.string().url().optional(),
		commitUrl: z.string().url().optional(),
		stack: z.array(z.string()).default([]),
		/** One-line result shown in the homepage hero when this is the latest contribution. Falls back to the title. */
		highlight: z.string().optional(),
		shortSummary: z.string(),
		concepts: z.array(z.string()),
		draft: z.boolean().default(false),
	}),
});

const blog = defineCollection({
	loader: glob({ pattern: '**/*.mdx', base: './src/content/blog' }),
	schema: z.object({
		title: z.string(),
		description: z.string(),
		lede: z.string().optional(),
		date: isoDate,
		updated: isoDate.optional(),
		tags: z.array(z.string()).default([]),
		/** What the reader should know before starting, shown in the post header. */
		prerequisites: z.string().optional(),
		/** Shown on the homepage. */
		featured: z.boolean().default(false),
		listLast: z.boolean().default(false),
		draft: z.boolean().default(false),
	}),
});

export const collections = { projects, contributions, blog };
