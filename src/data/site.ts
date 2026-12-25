export const site = {
	name: 'Ankit Jha',
	role: 'Staff AI Engineer',
	yearsExperience: 7,
	summary: 'AI systems and LLM inference infrastructure',
	description:
		'Ankit Jha is a Staff AI Engineer with 7+ years at Amazon, Meesho, Paytm, Innovaccer and PhysicsWallah. He builds production AI systems, from agents and retrieval down to LLM inference and request routing.',
	url: 'https://pyextreme.github.io',
	github: 'https://github.com/PyExtreme',
	linkedin: 'https://www.linkedin.com/in/ankit-jha42',
	email: 'ankitjha.email@gmail.com',
	location: 'New Delhi, India',
	openTo: 'Open to senior, staff and lead roles in AI systems',
};

export const navLinks = [
	{ href: '/projects/', label: 'Projects' },
	{ href: '/open-source/', label: 'Open source' },
	{ href: '/blog/', label: 'Blog' },
	{ href: '/about/', label: 'About' },
];

/** Keeps hyphenated identifiers such as "llm-d-router" on one line. Returns HTML. */
export function keepIdentifiers(text: string): string {
	const escaped = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
	return escaped.replace(/[\w.]+(?:-[\w.]+)+/g, (token) => `<span class="nowrap">${token}</span>`);
}
