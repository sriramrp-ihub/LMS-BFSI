import { SvgColor } from 'src/components/svg-color';

const icon = (name: string) => <SvgColor src={`/assets/icons/navbar/${name}.svg`} />;

export const instructorNav = [
  { title: 'Dashboard', path: '/instructor', icon: icon('ic-analytics') },
  { title: 'Course Management', path: '/instructor/courses', icon: icon('ic-library') },
  { title: 'Content Library', path: '/instructor/knowledge', icon: icon('ic-folder') },
  { title: 'Assessments', path: '/instructor/assessments', icon: icon('ic-assessment') },
  { title: 'Student Progress', path: '/instructor/students', icon: icon('ic-progress') },
  { title: 'Knowledge Upload', path: '/instructor/knowledge', icon: icon('ic-upload') },
  { title: 'AI Assistant', path: '/instructor/ai', icon: icon('ic-robot') },
  { title: 'Reports', path: '/instructor/reports', icon: icon('ic-report') },
  { title: 'Profile', path: '/instructor/profile', icon: icon('ic-user') },
  { title: 'Settings', path: '/instructor/settings', icon: icon('ic-settings') },
];
