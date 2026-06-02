import { SvgColor } from 'src/components/svg-color';

const icon = (name: string) => <SvgColor src={`/assets/icons/navbar/${name}.svg`} />;

export const learnerNav = [
  { title: 'Dashboard', path: '/learner', icon: icon('ic-analytics') },
  { title: 'My Learning', path: '/learner/courses', icon: icon('ic-book') },
  { title: 'My Courses', path: '/learner/courses', icon: icon('ic-library') },
  { title: 'Learning Path', path: '/learner/courses', icon: icon('ic-path') },
  { title: 'Assessments', path: '/learner/assessments', icon: icon('ic-assessment') },
  { title: 'Certificates', path: '/learner', icon: icon('ic-certificate') },
  { title: 'Progress', path: '/learner', icon: icon('ic-progress') },
  { title: 'Profile', path: '/learner/profile', icon: icon('ic-user') },
  { title: 'Settings', path: '/learner/settings', icon: icon('ic-settings') },
];
