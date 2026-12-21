from django.core.management.base import BaseCommand

from accounts.models import Skill

# Starter list of common IT skills. Each item has a standard name and optional aliases.
# Aliases let us match different ways people write the same skill (e.g. "JS" -> "JavaScript").
SKILLS = [
    # Frontend
    {"name": "HTML", "aliases": ["HTML5"]},
    {"name": "CSS", "aliases": ["CSS3"]},
    {"name": "JavaScript", "aliases": ["JS", "Java Script", "ECMAScript"]},
    {"name": "TypeScript", "aliases": ["TS"]},
    {"name": "React", "aliases": ["React.js", "ReactJS", "React JS"]},
    {"name": "Next.js", "aliases": ["NextJS", "Next JS"]},
    {"name": "Vue.js", "aliases": ["Vue", "VueJS", "Vue JS"]},
    {"name": "Angular", "aliases": ["AngularJS", "Angular JS"]},
    {"name": "Svelte", "aliases": ["SvelteKit"]},
    {"name": "jQuery", "aliases": []},
    {"name": "Bootstrap", "aliases": ["Bootstrap 5"]},
    {"name": "Tailwind CSS", "aliases": ["Tailwind", "TailwindCSS"]},
    {"name": "SASS", "aliases": ["SCSS"]},
    {"name": "Redux", "aliases": ["Redux Toolkit"]},
    {"name": "Webpack", "aliases": []},
    {"name": "Vite", "aliases": []},
    {"name": "Responsive Design", "aliases": ["Responsive Web Design"]},
    {"name": "REST API", "aliases": ["REST", "RESTful", "RESTful API", "REST APIs"]},

    # Backend
    {"name": "Python", "aliases": ["Python3"]},
    {"name": "Django", "aliases": ["Django REST Framework", "DRF"]},
    {"name": "Flask", "aliases": []},
    {"name": "FastAPI", "aliases": []},
    {"name": "Node.js", "aliases": ["Node", "NodeJS", "Node JS"]},
    {"name": "Express.js", "aliases": ["Express", "ExpressJS"]},
    {"name": "Java", "aliases": []},
    {"name": "Spring Boot", "aliases": ["Spring", "SpringBoot"]},
    {"name": "C", "aliases": []},
    {"name": "C++", "aliases": ["CPP"]},
    {"name": "C#", "aliases": ["C Sharp", "CSharp", ".NET", "ASP.NET"]},
    {"name": "PHP", "aliases": []},
    {"name": "Laravel", "aliases": []},
    {"name": "Ruby", "aliases": []},
    {"name": "Ruby on Rails", "aliases": ["Rails", "RoR"]},
    {"name": "Go", "aliases": ["Golang"]},
    {"name": "Kotlin", "aliases": []},
    {"name": "Swift", "aliases": []},
    {"name": "GraphQL", "aliases": []},
    {"name": "Microservices", "aliases": ["Microservice"]},

    # UI/UX
    {"name": "Figma", "aliases": []},
    {"name": "Adobe XD", "aliases": ["XD"]},
    {"name": "Sketch", "aliases": []},
    {"name": "Wireframing", "aliases": ["Wireframe", "Wireframes"]},
    {"name": "Prototyping", "aliases": ["Prototype", "Prototypes"]},
    {"name": "User Research", "aliases": ["UX Research"]},
    {"name": "Usability Testing", "aliases": ["Usability Test"]},
    {"name": "UI Design", "aliases": ["User Interface Design"]},
    {"name": "UX Design", "aliases": ["User Experience Design"]},
    {"name": "Design Systems", "aliases": ["Design System"]},
    {"name": "Accessibility", "aliases": ["WCAG", "Web Accessibility"]},
    {"name": "Adobe Photoshop", "aliases": ["Photoshop"]},
    {"name": "Adobe Illustrator", "aliases": ["Illustrator"]},
    {"name": "Canva", "aliases": []},

    # Databases
    {"name": "SQL", "aliases": []},
    {"name": "MySQL", "aliases": []},
    {"name": "PostgreSQL", "aliases": ["Postgres"]},
    {"name": "SQLite", "aliases": []},
    {"name": "MongoDB", "aliases": ["Mongo"]},
    {"name": "Redis", "aliases": []},
    {"name": "Firebase", "aliases": ["Firestore"]},
    {"name": "Oracle Database", "aliases": ["Oracle", "Oracle DB"]},
    {"name": "Microsoft SQL Server", "aliases": ["MSSQL", "SQL Server"]},
    {"name": "Database Design", "aliases": ["DB Design", "Database Modeling"]},

    # Tools / DevOps / other
    {"name": "Git", "aliases": []},
    {"name": "GitHub", "aliases": []},
    {"name": "GitLab", "aliases": []},
    {"name": "Bitbucket", "aliases": []},
    {"name": "Docker", "aliases": []},
    {"name": "Kubernetes", "aliases": ["K8s"]},
    {"name": "Linux", "aliases": ["Ubuntu"]},
    {"name": "AWS", "aliases": ["Amazon Web Services"]},
    {"name": "Azure", "aliases": ["Microsoft Azure"]},
    {"name": "Google Cloud", "aliases": ["GCP", "Google Cloud Platform"]},
    {"name": "CI/CD", "aliases": ["CI CD", "Continuous Integration", "Continuous Deployment"]},
    {"name": "Jira", "aliases": []},
    {"name": "Postman", "aliases": []},
    {"name": "VS Code", "aliases": ["Visual Studio Code"]},
    {"name": "npm", "aliases": []},
    {"name": "Yarn", "aliases": []},
    {"name": "Agile", "aliases": ["Agile Methodology"]},
    {"name": "Scrum", "aliases": []},
    {"name": "Unit Testing", "aliases": ["Unit Tests"]},
    {"name": "Jest", "aliases": []},
    {"name": "Selenium", "aliases": []},
    {"name": "Cypress", "aliases": []},
    {"name": "Swagger", "aliases": ["OpenAPI"]},

    # Data / AI basics common in IT CVs
    {"name": "Machine Learning", "aliases": ["ML"]},
    {"name": "Data Analysis", "aliases": ["Data Analytics"]},
    {"name": "Pandas", "aliases": []},
    {"name": "NumPy", "aliases": []},
    {"name": "TensorFlow", "aliases": []},
    {"name": "Power BI", "aliases": ["PowerBI"]},
    {"name": "Excel", "aliases": ["Microsoft Excel"]},

    # Mobile
    {"name": "React Native", "aliases": ["ReactNative"]},
    {"name": "Flutter", "aliases": []},
    {"name": "Dart", "aliases": []},
    {"name": "Android", "aliases": ["Android Development"]},
    {"name": "iOS", "aliases": ["iOS Development"]},

    # Other common IT skills
    {"name": "NoSQL", "aliases": []},
    {"name": "R", "aliases": ["R Language"]},
    {"name": "Scala", "aliases": []},
    {"name": "MATLAB", "aliases": []},

    # Extra skill names used by the job dataset.
    {"name": "Active Directory", "aliases": ["AD"]},
    {"name": "Cybersecurity", "aliases": ["Cyber Security", "Information Security"]},
    {"name": "Firewall", "aliases": ["Firewalls"]},
    {"name": "Manual Testing", "aliases": ["Manual QA", "Manual Test"]},
    {"name": "Networking", "aliases": ["Computer Networks", "Network Administration"]},
    {"name": "Salesforce", "aliases": ["SFDC"]},
    {"name": "SAP", "aliases": ["SAP ERP"]},
    {"name": "SIEM", "aliases": ["Security Information and Event Management"]},
    {"name": "Troubleshooting", "aliases": ["Debugging"]},
    {"name": "Unity", "aliases": ["Unity3D"]},
    {"name": "Unreal Engine", "aliases": ["Unreal", "UE4", "UE5"]},
    {"name": "Windows", "aliases": ["Windows Server"]},
    {"name": "WordPress", "aliases": ["Wordpress"]},
    {"name": "Scikit-learn", "aliases": ["Sklearn", "scikit learn"]},
    {"name": "PyTorch", "aliases": ["Torch"]},
    {"name": "Tableau", "aliases": []},
]


class Command(BaseCommand):
    help = "Load a starter list of IT skills into the database."

    def handle(self, *args, **options):
        created_count = 0
        updated_count = 0

        for item in SKILLS:
            skill, created = Skill.objects.get_or_create(
                name=item["name"],
                defaults={"aliases": item["aliases"]},
            )
            if created:
                created_count += 1
            else:
                # If the skill already exists, update its aliases.
                skill.aliases = item["aliases"]
                skill.save(update_fields=["aliases"])
                updated_count += 1

        self.stdout.write(self.style.SUCCESS(
            f"Skills loaded. Created: {created_count}, Updated: {updated_count}, Total: {len(SKILLS)}"
        ))
