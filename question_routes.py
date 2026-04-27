"""
routes/question_routes.py — Question bank with Role-Based tracks
  GET /api/questions                  ?role=software_engineer&difficulty=all&count=5
  GET /api/questions/<question_id>
  GET /api/questions/categories
  GET /api/questions/roles            ← NEW: list all roles
"""

from flask import Blueprint, request, jsonify
import random

question_bp = Blueprint("questions", __name__)

# ══════════════════════════════════════════════════════════════
# GENERAL QUESTION BANK (all roles)
# ══════════════════════════════════════════════════════════════
QUESTION_BANK = {
    "behavioral": [
        {"id": "b01", "text": "Tell me about yourself and your professional background.", "category": "behavioral", "difficulty": "easy", "tips": ["Keep it under 2 minutes", "Focus on relevant experience", "End with why you're excited about this role"]},
        {"id": "b02", "text": "Describe a challenging project you worked on and how you overcame obstacles.", "category": "behavioral", "difficulty": "medium", "tips": ["Use the STAR method", "Quantify the challenge", "Highlight your specific actions"]},
        {"id": "b03", "text": "Tell me about a conflict with a team member and how you resolved it.", "category": "behavioral", "difficulty": "medium", "tips": ["Stay neutral and professional", "Focus on the resolution", "Show what you learned"]},
        {"id": "b04", "text": "What is your greatest professional achievement so far?", "category": "behavioral", "difficulty": "easy", "tips": ["Use metrics and numbers", "Explain your direct contribution", "Relate it to the job you want"]},
        {"id": "b05", "text": "Describe a time you had to meet a tight deadline. How did you manage it?", "category": "behavioral", "difficulty": "medium", "tips": ["Show prioritisation skills", "Mention tools/processes you used", "Include the outcome"]},
        {"id": "b06", "text": "Tell me about a time you demonstrated leadership without a formal title.", "category": "behavioral", "difficulty": "hard", "tips": ["Show influence without authority", "Highlight team impact", "Include concrete results"]},
        {"id": "b07", "text": "Describe a situation where you had to learn something quickly. How did you approach it?", "category": "behavioral", "difficulty": "medium", "tips": ["Show a growth mindset", "Mention specific learning strategies", "Share the outcome"]},
        {"id": "b08", "text": "Tell me about a time you failed. What did you learn from it?", "category": "behavioral", "difficulty": "hard", "tips": ["Be honest and self-aware", "Focus on the lesson", "Show how you applied it later"]},
        {"id": "b09", "text": "Describe a situation where you had to persuade someone who disagreed with you.", "category": "behavioral", "difficulty": "hard", "tips": ["Show empathy and active listening", "Explain your persuasion approach", "State the final outcome"]},
        {"id": "b10", "text": "How do you prioritise tasks when you have multiple competing deadlines?", "category": "behavioral", "difficulty": "easy", "tips": ["Mention a prioritisation framework", "Give a real example", "Show flexibility and communication"]},
    ],
    "technical": [
        {"id": "t01", "text": "Explain the difference between REST and GraphQL APIs.", "category": "technical", "difficulty": "medium", "tips": ["Cover data fetching differences", "Mention over/under-fetching", "Give a use case for each"]},
        {"id": "t02", "text": "How would you design a scalable database architecture for a social media platform with 100 million users?", "category": "technical", "difficulty": "hard", "tips": ["Discuss SQL vs NoSQL trade-offs", "Cover sharding and replication", "Think about read/write ratios"]},
        {"id": "t03", "text": "What is the difference between SQL and NoSQL databases? When would you use each?", "category": "technical", "difficulty": "medium", "tips": ["Cover ACID vs BASE", "Give concrete examples", "Discuss scalability differences"]},
        {"id": "t04", "text": "Explain microservices architecture and its advantages over monolithic systems.", "category": "technical", "difficulty": "hard", "tips": ["Cover service independence", "Discuss deployment and scaling", "Mention the challenges too"]},
        {"id": "t05", "text": "What are the SOLID principles in software engineering? Provide an example for each.", "category": "technical", "difficulty": "hard", "tips": ["Cover all 5 principles clearly", "Use short code examples if possible", "Explain why each matters"]},
        {"id": "t06", "text": "How does garbage collection work in modern programming languages?", "category": "technical", "difficulty": "medium", "tips": ["Explain mark-and-sweep or reference counting", "Mention generational GC", "Discuss memory management trade-offs"]},
        {"id": "t07", "text": "What is the time complexity of common sorting algorithms and when would you use each?", "category": "technical", "difficulty": "medium", "tips": ["Cover at least 3 algorithms", "Use Big-O notation", "Mention space complexity too"]},
        {"id": "t08", "text": "How would you implement authentication and authorisation in a web application?", "category": "technical", "difficulty": "hard", "tips": ["Cover JWT vs sessions", "Discuss OAuth if relevant", "Mention security best practices"]},
        {"id": "t09", "text": "Explain the concept of containerisation with Docker and its benefits.", "category": "technical", "difficulty": "medium", "tips": ["Compare to VMs", "Cover portability and isolation", "Mention orchestration briefly"]},
        {"id": "t10", "text": "What is CI/CD and how would you set up a pipeline for a web application?", "category": "technical", "difficulty": "medium", "tips": ["Define each stage", "Mention specific tools", "Cover testing and deployment steps"]},
    ],
    "situational": [
        {"id": "s01", "text": "If you discovered a critical security vulnerability in production right before a major product launch, what would you do?", "category": "situational", "difficulty": "hard", "tips": ["Show urgency and calm", "Mention stakeholder communication", "Prioritise user safety over timeline"]},
        {"id": "s02", "text": "Your manager disagrees with your technical approach. How do you handle it?", "category": "situational", "difficulty": "medium", "tips": ["Show respect and openness", "Use data to support your view", "Be willing to compromise"]},
        {"id": "s03", "text": "You are assigned a project with very unclear requirements. How do you proceed?", "category": "situational", "difficulty": "medium", "tips": ["Identify stakeholders to consult", "Document assumptions", "Propose a discovery phase"]},
        {"id": "s04", "text": "A key teammate is struggling and falling behind on their deliverables. What steps do you take?", "category": "situational", "difficulty": "easy", "tips": ["Show empathy first", "Offer concrete help", "Involve management if needed"]},
        {"id": "s05", "text": "You are given two equally urgent tasks but only have time to complete one today. How do you decide?", "category": "situational", "difficulty": "medium", "tips": ["Show a decision framework", "Mention stakeholder communication", "Document the trade-off"]},
        {"id": "s06", "text": "How would you handle receiving critical feedback about your work in front of your team?", "category": "situational", "difficulty": "medium", "tips": ["Stay professional and open", "Ask clarifying questions", "Plan a follow-up privately if needed"]},
        {"id": "s07", "text": "Your team is asked to deliver a project in half the usual time with the same scope. What do you do?", "category": "situational", "difficulty": "hard", "tips": ["Scope negotiation is valid", "Prioritise MVP features", "Communicate risks proactively"]},
        {"id": "s08", "text": "A client is unhappy with your deliverable even though it met all stated requirements. How do you respond?", "category": "situational", "difficulty": "hard", "tips": ["Listen and validate their feelings", "Identify the expectation gap", "Propose a solution path"]},
    ],
}

# ══════════════════════════════════════════════════════════════
# ROLE-BASED QUESTION BANK
# ══════════════════════════════════════════════════════════════
ROLE_QUESTIONS = {

    "software_engineer": [
        {"id": "se01", "text": "Walk me through how you would design a URL shortening service like bit.ly.", "category": "technical", "difficulty": "hard", "role": "software_engineer", "tips": ["Start with requirements", "Cover data model and API design", "Discuss scaling and caching"]},
        {"id": "se02", "text": "How do you approach code reviews? What do you look for?", "category": "technical", "difficulty": "medium", "role": "software_engineer", "tips": ["Mention code quality, readability, logic", "Talk about constructive feedback", "Give a real example"]},
        {"id": "se03", "text": "Explain the concept of technical debt. How have you managed it in past projects?", "category": "technical", "difficulty": "medium", "role": "software_engineer", "tips": ["Define technical debt clearly", "Give a real example", "Explain how you balanced short and long term"]},
        {"id": "se04", "text": "Describe your debugging process when you encounter a production issue.", "category": "technical", "difficulty": "medium", "role": "software_engineer", "tips": ["Mention logging and monitoring", "Describe systematic isolation", "Talk about post-mortem process"]},
        {"id": "se05", "text": "How do you ensure the code you write is maintainable and scalable?", "category": "technical", "difficulty": "medium", "role": "software_engineer", "tips": ["Mention design patterns", "Talk about documentation", "Cover testing practices"]},
        {"id": "se06", "text": "What is your experience with Agile or Scrum? How has it affected your work?", "category": "behavioral", "difficulty": "easy", "role": "software_engineer", "tips": ["Explain sprints and ceremonies", "Give a real team example", "Mention what you liked or improved"]},
        {"id": "se07", "text": "How do you stay updated with new technologies and programming languages?", "category": "behavioral", "difficulty": "easy", "role": "software_engineer", "tips": ["Mention blogs, courses, open source", "Give a specific recent learning", "Show continuous growth mindset"]},
        {"id": "se08", "text": "Describe a time when you had to optimise a slow-performing application.", "category": "behavioral", "difficulty": "hard", "role": "software_engineer", "tips": ["Identify the bottleneck first", "Mention profiling tools", "Quantify the improvement achieved"]},
        {"id": "se09", "text": "Explain the differences between unit testing, integration testing, and end-to-end testing.", "category": "technical", "difficulty": "medium", "role": "software_engineer", "tips": ["Cover scope and purpose of each", "Mention tools like Jest, Pytest", "Discuss test pyramid concept"]},
        {"id": "se10", "text": "How would you handle a disagreement with your tech lead about the architecture of a new feature?", "category": "situational", "difficulty": "hard", "role": "software_engineer", "tips": ["Show respect but confidence", "Use data and prototypes", "Focus on best outcome for product"]},
    ],

    "data_scientist": [
        {"id": "ds01", "text": "How do you approach a new data science problem from scratch?", "category": "technical", "difficulty": "medium", "role": "data_scientist", "tips": ["Cover problem definition, data collection, EDA", "Mention model selection and evaluation", "Talk about deployment and monitoring"]},
        {"id": "ds02", "text": "Explain the bias-variance tradeoff in machine learning.", "category": "technical", "difficulty": "hard", "role": "data_scientist", "tips": ["Define bias and variance clearly", "Explain underfitting and overfitting", "Give an example with a model"]},
        {"id": "ds03", "text": "How do you handle missing data in a dataset?", "category": "technical", "difficulty": "medium", "role": "data_scientist", "tips": ["Mention imputation techniques", "Cover dropping vs filling strategies", "Discuss domain knowledge role"]},
        {"id": "ds04", "text": "Describe a time your model performed well in testing but poorly in production. What did you do?", "category": "behavioral", "difficulty": "hard", "role": "data_scientist", "tips": ["Discuss data drift", "Cover train-test distribution mismatch", "Explain monitoring and retraining"]},
        {"id": "ds05", "text": "How would you explain a complex machine learning model to a non-technical stakeholder?", "category": "situational", "difficulty": "medium", "role": "data_scientist", "tips": ["Use analogies and visuals", "Focus on business impact not math", "Avoid jargon completely"]},
        {"id": "ds06", "text": "What metrics would you use to evaluate a classification model and why?", "category": "technical", "difficulty": "medium", "role": "data_scientist", "tips": ["Cover precision, recall, F1, AUC", "Mention class imbalance impact", "Connect to business objective"]},
        {"id": "ds07", "text": "How do you validate that your model is not just memorising the training data?", "category": "technical", "difficulty": "medium", "role": "data_scientist", "tips": ["Cross validation", "Hold-out test set", "Regularisation techniques"]},
        {"id": "ds08", "text": "Describe your experience with feature engineering. Give a specific example.", "category": "behavioral", "difficulty": "medium", "role": "data_scientist", "tips": ["Give a concrete example", "Explain the impact on model performance", "Mention domain knowledge used"]},
        {"id": "ds09", "text": "What is the difference between supervised, unsupervised, and reinforcement learning?", "category": "technical", "difficulty": "easy", "role": "data_scientist", "tips": ["Define each clearly", "Give a use case for each", "Mention real algorithms for each"]},
        {"id": "ds10", "text": "How would you approach building a recommendation system for an e-commerce platform?", "category": "technical", "difficulty": "hard", "role": "data_scientist", "tips": ["Collaborative vs content-based filtering", "Cold start problem", "Evaluation metrics like CTR, NDCG"]},
    ],

    "product_manager": [
        {"id": "pm01", "text": "How do you prioritise features in a product roadmap when stakeholders have conflicting needs?", "category": "situational", "difficulty": "hard", "role": "product_manager", "tips": ["Use frameworks like RICE or MoSCoW", "Show stakeholder alignment process", "Focus on user and business value"]},
        {"id": "pm02", "text": "Tell me about a product you launched. What was your role and what was the outcome?", "category": "behavioral", "difficulty": "medium", "role": "product_manager", "tips": ["Cover your specific contributions", "Mention metrics and results", "Include what you learned"]},
        {"id": "pm03", "text": "How do you define and measure the success of a product feature?", "category": "technical", "difficulty": "medium", "role": "product_manager", "tips": ["Define KPIs before launch", "Cover quantitative and qualitative metrics", "Mention A/B testing"]},
        {"id": "pm04", "text": "Describe how you gather and incorporate user feedback into the product.", "category": "behavioral", "difficulty": "medium", "role": "product_manager", "tips": ["Mention user interviews, surveys, analytics", "Show how you synthesise feedback", "Give a real example of a change made"]},
        {"id": "pm05", "text": "How would you improve a product that has declining user engagement?", "category": "situational", "difficulty": "hard", "role": "product_manager", "tips": ["Diagnose before prescribing", "Check activation, retention, referral funnels", "Prioritise quick wins vs long-term fixes"]},
        {"id": "pm06", "text": "How do you work with engineering teams to ensure features are built as intended?", "category": "behavioral", "difficulty": "medium", "role": "product_manager", "tips": ["Clear requirements and specs", "Regular syncs and demos", "Balancing flexibility with scope"]},
        {"id": "pm07", "text": "What is your approach to competitive analysis?", "category": "technical", "difficulty": "easy", "role": "product_manager", "tips": ["Cover direct and indirect competitors", "Feature matrix and positioning", "User perception research"]},
        {"id": "pm08", "text": "Describe a time when you had to kill a feature or product. How did you handle it?", "category": "behavioral", "difficulty": "hard", "role": "product_manager", "tips": ["Data-driven decision making", "Stakeholder communication", "Learning from the experience"]},
        {"id": "pm09", "text": "How do you write a product requirements document (PRD)?", "category": "technical", "difficulty": "medium", "role": "product_manager", "tips": ["Cover goals, user stories, success metrics", "Mention edge cases and out-of-scope", "Collaboration with design and engineering"]},
        {"id": "pm10", "text": "If you were the PM for Instagram, what one feature would you add and why?", "category": "situational", "difficulty": "hard", "role": "product_manager", "tips": ["Identify a real user pain point", "Back it with data or research", "Define success metrics for the feature"]},
    ],

    "hr_manager": [
        {"id": "hr01", "text": "How do you handle a situation where an employee is consistently underperforming?", "category": "situational", "difficulty": "hard", "role": "hr_manager", "tips": ["Start with empathy and facts", "Discuss PIP process", "Balance business and human side"]},
        {"id": "hr02", "text": "Describe your approach to conducting a fair and effective hiring process.", "category": "behavioral", "difficulty": "medium", "role": "hr_manager", "tips": ["Structured interviews", "Diverse hiring panels", "Clear evaluation criteria"]},
        {"id": "hr03", "text": "How do you handle conflicts between two employees or departments?", "category": "situational", "difficulty": "hard", "role": "hr_manager", "tips": ["Listen to both sides", "Stay neutral and facts-based", "Focus on resolution not blame"]},
        {"id": "hr04", "text": "What strategies have you used to improve employee retention?", "category": "behavioral", "difficulty": "medium", "role": "hr_manager", "tips": ["Mention engagement surveys", "Career growth programmes", "Recognition and compensation review"]},
        {"id": "hr05", "text": "How do you ensure company policies are communicated and followed consistently?", "category": "technical", "difficulty": "medium", "role": "hr_manager", "tips": ["Onboarding and training", "Regular policy reviews", "Clear communication channels"]},
        {"id": "hr06", "text": "Describe a time you had to deliver difficult news to an employee. How did you handle it?", "category": "behavioral", "difficulty": "hard", "role": "hr_manager", "tips": ["Be direct and compassionate", "Prepare in advance", "Follow up with support"]},
        {"id": "hr07", "text": "How do you build a strong and positive company culture?", "category": "situational", "difficulty": "medium", "role": "hr_manager", "tips": ["Define values with leadership", "Employee-led initiatives", "Consistent recognition"]},
        {"id": "hr08", "text": "What is your approach to diversity, equity, and inclusion in the workplace?", "category": "behavioral", "difficulty": "medium", "role": "hr_manager", "tips": ["Concrete DEI initiatives", "Data-driven progress tracking", "Inclusive hiring and culture"]},
        {"id": "hr09", "text": "How do you manage the onboarding process for new employees effectively?", "category": "technical", "difficulty": "easy", "role": "hr_manager", "tips": ["Structured 30-60-90 day plan", "Buddy or mentor system", "Regular check-ins"]},
        {"id": "hr10", "text": "How do you stay updated with changing labour laws and HR compliance requirements?", "category": "behavioral", "difficulty": "easy", "role": "hr_manager", "tips": ["Professional HR associations", "Legal counsel partnerships", "Continuous learning habit"]},
    ],

    "devops_engineer": [
        {"id": "dv01", "text": "Explain your approach to designing a CI/CD pipeline from scratch.", "category": "technical", "difficulty": "hard", "role": "devops_engineer", "tips": ["Cover source control, build, test, deploy stages", "Mention tools like Jenkins, GitHub Actions", "Discuss rollback strategies"]},
        {"id": "dv02", "text": "How do you monitor a production system and respond to incidents?", "category": "technical", "difficulty": "hard", "role": "devops_engineer", "tips": ["Mention monitoring tools like Prometheus, Grafana", "Cover alerting and on-call process", "Discuss post-incident reviews"]},
        {"id": "dv03", "text": "Describe the differences between containers and virtual machines.", "category": "technical", "difficulty": "medium", "role": "devops_engineer", "tips": ["Cover isolation level and overhead", "Mention Docker vs VMware", "Discuss use cases for each"]},
        {"id": "dv04", "text": "How would you implement infrastructure as code for a cloud environment?", "category": "technical", "difficulty": "hard", "role": "devops_engineer", "tips": ["Mention Terraform, Ansible, CloudFormation", "Cover state management", "Discuss environment parity"]},
        {"id": "dv05", "text": "What strategies do you use to ensure high availability and disaster recovery?", "category": "technical", "difficulty": "hard", "role": "devops_engineer", "tips": ["Cover RTO and RPO concepts", "Multi-region and failover strategies", "Backup and restore testing"]},
        {"id": "dv06", "text": "Explain how Kubernetes manages containerised workloads.", "category": "technical", "difficulty": "hard", "role": "devops_engineer", "tips": ["Cover pods, deployments, services", "Mention auto-scaling", "Discuss health checks and rolling updates"]},
        {"id": "dv07", "text": "How do you handle secrets and sensitive configuration in a DevOps environment?", "category": "technical", "difficulty": "medium", "role": "devops_engineer", "tips": ["Mention Vault, AWS Secrets Manager", "Never hardcode secrets", "Cover secret rotation"]},
        {"id": "dv08", "text": "Describe a major production outage you were involved in. How was it resolved?", "category": "behavioral", "difficulty": "hard", "role": "devops_engineer", "tips": ["Use STAR method", "Show calm under pressure", "Focus on the fix and prevention"]},
        {"id": "dv09", "text": "What is the difference between blue-green deployment and canary deployment?", "category": "technical", "difficulty": "medium", "role": "devops_engineer", "tips": ["Define both clearly", "Cover risk and cost differences", "Give a use case for each"]},
        {"id": "dv10", "text": "How do you foster a DevOps culture in a team that is used to working in silos?", "category": "behavioral", "difficulty": "medium", "role": "devops_engineer", "tips": ["Shared ownership mindset", "Cross-team collaboration tools", "Start with small wins"]},
    ],

    "mobile_developer": [
        {"id": "mb01", "text": "What are the key differences between native, hybrid, and cross-platform mobile development?", "category": "technical", "difficulty": "medium", "role": "mobile_developer", "tips": ["Cover performance and UX trade-offs", "Mention React Native, Flutter vs Swift/Kotlin", "Give a recommendation with reasoning"]},
        {"id": "mb02", "text": "How do you optimise the performance of a mobile app?", "category": "technical", "difficulty": "hard", "role": "mobile_developer", "tips": ["Cover memory, battery, and network", "Mention lazy loading and caching", "Profiling tools like Xcode Instruments"]},
        {"id": "mb03", "text": "Explain the mobile app lifecycle on iOS or Android.", "category": "technical", "difficulty": "medium", "role": "mobile_developer", "tips": ["Cover foreground, background, suspended states", "Mention key lifecycle callbacks", "Discuss memory management implications"]},
        {"id": "mb04", "text": "How do you handle offline functionality in a mobile application?", "category": "technical", "difficulty": "hard", "role": "mobile_developer", "tips": ["Local database like SQLite or Room", "Sync strategies when back online", "User experience during offline mode"]},
        {"id": "mb05", "text": "Describe your approach to mobile app security.", "category": "technical", "difficulty": "hard", "role": "mobile_developer", "tips": ["Secure storage for tokens/passwords", "Certificate pinning", "Input validation and obfuscation"]},
        {"id": "mb06", "text": "How do you approach testing a mobile application?", "category": "technical", "difficulty": "medium", "role": "mobile_developer", "tips": ["Unit, UI, and integration tests", "Mention XCTest, Espresso, Detox", "Real device vs emulator testing"]},
        {"id": "mb07", "text": "What is your experience with push notifications? How do you implement them?", "category": "technical", "difficulty": "medium", "role": "mobile_developer", "tips": ["FCM and APNs", "Deep linking from notifications", "Permission handling best practices"]},
        {"id": "mb08", "text": "How do you manage app state in a complex mobile application?", "category": "technical", "difficulty": "hard", "role": "mobile_developer", "tips": ["State management patterns (Redux, MobX, Bloc)", "Local vs global state", "Persistence across sessions"]},
        {"id": "mb09", "text": "Describe a challenging bug you fixed in a mobile app. What was your process?", "category": "behavioral", "difficulty": "medium", "role": "mobile_developer", "tips": ["Reproduce the bug first", "Use systematic debugging tools", "Quantify the impact of the fix"]},
        {"id": "mb10", "text": "How do you ensure your app provides a great user experience across different screen sizes and devices?", "category": "technical", "difficulty": "medium", "role": "mobile_developer", "tips": ["Responsive layouts and constraints", "Test on multiple devices and OS versions", "Accessibility considerations"]},
    ],

    "ui_ux_designer": [
        {"id": "ux01", "text": "Walk me through your design process from user research to final delivery.", "category": "technical", "difficulty": "medium", "role": "ui_ux_designer", "tips": ["Cover discover, define, design, deliver", "Mention user interviews, wireframes, prototypes", "Show iteration based on feedback"]},
        {"id": "ux02", "text": "How do you balance user needs with business constraints in your designs?", "category": "situational", "difficulty": "hard", "role": "ui_ux_designer", "tips": ["Show both user and business empathy", "Prioritise with impact vs effort matrix", "Give a real example of a trade-off"]},
        {"id": "ux03", "text": "Describe a time when user research changed the direction of your design.", "category": "behavioral", "difficulty": "medium", "role": "ui_ux_designer", "tips": ["Show listening over assumptions", "Describe the research method used", "Quantify the impact of the change"]},
        {"id": "ux04", "text": "How do you conduct usability testing and what do you do with the results?", "category": "technical", "difficulty": "medium", "role": "ui_ux_designer", "tips": ["Moderated vs unmoderated testing", "5-user rule and think-aloud protocol", "Synthesising insights into actionable changes"]},
        {"id": "ux05", "text": "Explain the principles of accessibility in design. How do you implement them?", "category": "technical", "difficulty": "medium", "role": "ui_ux_designer", "tips": ["WCAG guidelines", "Colour contrast, screen readers, keyboard nav", "Testing with assistive technologies"]},
        {"id": "ux06", "text": "How do you collaborate with developers to ensure your designs are implemented correctly?", "category": "behavioral", "difficulty": "medium", "role": "ui_ux_designer", "tips": ["Design handoff with Figma/Zeplin", "Regular design reviews during development", "Being flexible about implementation constraints"]},
        {"id": "ux07", "text": "Describe your experience with design systems. Have you built or contributed to one?", "category": "behavioral", "difficulty": "hard", "role": "ui_ux_designer", "tips": ["Components, tokens, documentation", "Consistency across product", "Governance and contribution process"]},
        {"id": "ux08", "text": "How do you measure the success of a design?", "category": "technical", "difficulty": "medium", "role": "ui_ux_designer", "tips": ["Usability metrics: task completion, error rate", "Business metrics: conversion, retention", "Qualitative: user satisfaction, NPS"]},
        {"id": "ux09", "text": "Tell me about a design you are most proud of and why.", "category": "behavioral", "difficulty": "easy", "role": "ui_ux_designer", "tips": ["Show your process, not just the outcome", "Explain the user problem you solved", "Quantify the impact if possible"]},
        {"id": "ux10", "text": "How do you handle negative feedback on your designs from stakeholders or users?", "category": "behavioral", "difficulty": "medium", "role": "ui_ux_designer", "tips": ["Separate ego from work", "Seek to understand the concern first", "Use data to defend or revise decisions"]},
    ],

    "business_analyst": [
        {"id": "ba01", "text": "How do you gather and document business requirements from stakeholders?", "category": "technical", "difficulty": "medium", "role": "business_analyst", "tips": ["Interviews, workshops, surveys", "Use cases and user stories", "Validation and sign-off process"]},
        {"id": "ba02", "text": "Describe a time you identified a process inefficiency and how you improved it.", "category": "behavioral", "difficulty": "medium", "role": "business_analyst", "tips": ["Quantify the inefficiency", "Show your analysis approach", "Measure the improvement achieved"]},
        {"id": "ba03", "text": "How do you handle conflicting requirements from different stakeholders?", "category": "situational", "difficulty": "hard", "role": "business_analyst", "tips": ["Facilitate alignment meetings", "Use priority frameworks", "Document decisions and rationale"]},
        {"id": "ba04", "text": "Explain the difference between functional and non-functional requirements.", "category": "technical", "difficulty": "easy", "role": "business_analyst", "tips": ["Functional: what system should do", "Non-functional: how system should perform", "Give examples of each"]},
        {"id": "ba05", "text": "How do you create and maintain a business requirements document (BRD)?", "category": "technical", "difficulty": "medium", "role": "business_analyst", "tips": ["Cover scope, objectives, requirements", "Versioning and change management", "Stakeholder approval process"]},
        {"id": "ba06", "text": "Describe your experience with data analysis. What tools do you use?", "category": "behavioral", "difficulty": "medium", "role": "business_analyst", "tips": ["Excel, SQL, Tableau, Power BI", "Give a specific analysis you performed", "Show how insights drove decisions"]},
        {"id": "ba07", "text": "How do you ensure that a project stays aligned with business objectives throughout its lifecycle?", "category": "situational", "difficulty": "hard", "role": "business_analyst", "tips": ["Regular stakeholder reviews", "Traceability matrix", "Change impact assessment"]},
        {"id": "ba08", "text": "What is your process for conducting a gap analysis?", "category": "technical", "difficulty": "medium", "role": "business_analyst", "tips": ["Define current vs desired state", "Identify gaps clearly", "Prioritise and create action plan"]},
        {"id": "ba09", "text": "How do you work with technical teams to translate business requirements into technical specifications?", "category": "behavioral", "difficulty": "medium", "role": "business_analyst", "tips": ["Clear documentation and diagrams", "Regular syncs with developers", "Being a bridge not a bottleneck"]},
        {"id": "ba10", "text": "Describe a time when a project you worked on failed to meet its objectives. What happened?", "category": "behavioral", "difficulty": "hard", "role": "business_analyst", "tips": ["Be honest and analytical", "Focus on lessons learned", "Show what you changed next time"]},
    ],

    "cybersecurity": [
        {"id": "cs01", "text": "Explain the concept of defence in depth and how you would apply it.", "category": "technical", "difficulty": "hard", "role": "cybersecurity", "tips": ["Multiple layers of security controls", "Network, application, data layers", "Give a real-world architecture example"]},
        {"id": "cs02", "text": "How would you respond to a data breach in your organisation?", "category": "situational", "difficulty": "hard", "role": "cybersecurity", "tips": ["Contain, assess, notify, recover", "Legal and regulatory obligations", "Post-incident review and hardening"]},
        {"id": "cs03", "text": "Describe the difference between symmetric and asymmetric encryption.", "category": "technical", "difficulty": "medium", "role": "cybersecurity", "tips": ["AES vs RSA examples", "Key management differences", "Use cases for each"]},
        {"id": "cs04", "text": "What is the OWASP Top 10 and how do you use it in your work?", "category": "technical", "difficulty": "medium", "role": "cybersecurity", "tips": ["Name key vulnerabilities like SQL injection, XSS", "How you test for them", "Mitigation strategies"]},
        {"id": "cs05", "text": "How do you conduct a penetration test? Describe your methodology.", "category": "technical", "difficulty": "hard", "role": "cybersecurity", "tips": ["Reconnaissance, scanning, exploitation, reporting", "Legal authorization first", "Responsible disclosure"]},
        {"id": "cs06", "text": "What is zero trust architecture and why is it important?", "category": "technical", "difficulty": "hard", "role": "cybersecurity", "tips": ["Never trust, always verify principle", "Identity-based access control", "Micro-segmentation"]},
        {"id": "cs07", "text": "How do you stay updated with the latest cybersecurity threats and vulnerabilities?", "category": "behavioral", "difficulty": "easy", "role": "cybersecurity", "tips": ["CVE databases, threat intelligence feeds", "Security communities and conferences", "Continuous learning certifications"]},
        {"id": "cs08", "text": "Describe a time you identified and mitigated a security vulnerability.", "category": "behavioral", "difficulty": "hard", "role": "cybersecurity", "tips": ["How you discovered it", "Impact assessment", "Mitigation steps and verification"]},
        {"id": "cs09", "text": "How do you balance security requirements with business productivity needs?", "category": "situational", "difficulty": "hard", "role": "cybersecurity", "tips": ["Risk-based approach", "Security by design not bolt-on", "Educating stakeholders on trade-offs"]},
        {"id": "cs10", "text": "Explain how you would secure a cloud environment.", "category": "technical", "difficulty": "hard", "role": "cybersecurity", "tips": ["IAM and least privilege", "Encryption at rest and in transit", "Cloud-native security tools"]},
    ],

    "ml_engineer": [
        {"id": "ml01", "text": "How do you take a machine learning model from research to production?", "category": "technical", "difficulty": "hard", "role": "ml_engineer", "tips": ["Cover model packaging, API serving, monitoring", "Mention MLflow, Docker, Kubernetes", "Discuss versioning and rollback"]},
        {"id": "ml02", "text": "What is model drift and how do you detect and handle it?", "category": "technical", "difficulty": "hard", "role": "ml_engineer", "tips": ["Data drift vs concept drift", "Statistical monitoring methods", "Retraining pipelines and triggers"]},
        {"id": "ml03", "text": "Explain the difference between batch inference and real-time inference.", "category": "technical", "difficulty": "medium", "role": "ml_engineer", "tips": ["Latency vs throughput trade-off", "Use cases for each", "Infrastructure differences"]},
        {"id": "ml04", "text": "How do you design a feature store and why is it important?", "category": "technical", "difficulty": "hard", "role": "ml_engineer", "tips": ["Offline vs online feature store", "Feature reuse and consistency", "Tools like Feast, Tecton"]},
        {"id": "ml05", "text": "Describe your experience with MLOps. What tools and practices have you used?", "category": "behavioral", "difficulty": "hard", "role": "ml_engineer", "tips": ["CI/CD for ML pipelines", "Experiment tracking with MLflow/W&B", "Model registry and governance"]},
        {"id": "ml06", "text": "How do you optimise the performance and reduce the latency of a deployed model?", "category": "technical", "difficulty": "hard", "role": "ml_engineer", "tips": ["Model quantisation and pruning", "ONNX and TensorRT", "Caching and batching strategies"]},
        {"id": "ml07", "text": "What is A/B testing in the context of ML models? How do you run one?", "category": "technical", "difficulty": "medium", "role": "ml_engineer", "tips": ["Statistical significance", "Champion-challenger framework", "Guardrail metrics"]},
        {"id": "ml08", "text": "How do you ensure fairness and reduce bias in machine learning models?", "category": "behavioral", "difficulty": "hard", "role": "ml_engineer", "tips": ["Bias detection in training data", "Fairness metrics", "Responsible AI frameworks"]},
        {"id": "ml09", "text": "Describe a challenging ML project you worked on end-to-end.", "category": "behavioral", "difficulty": "hard", "role": "ml_engineer", "tips": ["Show full lifecycle ownership", "Quantify the business impact", "Highlight technical challenges solved"]},
        {"id": "ml10", "text": "How do you collaborate with data scientists to productionise their models?", "category": "behavioral", "difficulty": "medium", "role": "ml_engineer", "tips": ["Code reviews and refactoring", "Agreed interfaces and contracts", "Iterative feedback loop"]},
    ],
}

# ── Role metadata ────────────────────────────────────────────
ROLES = {
    "software_engineer": {"label": "Software Engineer", "icon": "💻", "description": "Full stack, backend, frontend, system design"},
    "data_scientist":    {"label": "Data Scientist",    "icon": "📊", "description": "ML models, data analysis, statistics"},
    "product_manager":   {"label": "Product Manager",   "icon": "🎯", "description": "Roadmap, stakeholders, product strategy"},
    "hr_manager":        {"label": "HR Manager",        "icon": "👥", "description": "People management, hiring, culture"},
    "devops_engineer":   {"label": "DevOps Engineer",   "icon": "☁️", "description": "CI/CD, cloud, infrastructure, containers"},
    "mobile_developer":  {"label": "Mobile Developer",  "icon": "📱", "description": "iOS, Android, React Native, Flutter"},
    "ui_ux_designer":    {"label": "UI/UX Designer",    "icon": "🎨", "description": "Design process, user research, prototyping"},
    "business_analyst":  {"label": "Business Analyst",  "icon": "📈", "description": "Requirements, process improvement, data"},
    "cybersecurity":     {"label": "Cybersecurity",     "icon": "🔒", "description": "Security, penetration testing, compliance"},
    "ml_engineer":       {"label": "ML Engineer",       "icon": "🤖", "description": "MLOps, model deployment, production ML"},
}


# ── Helpers ───────────────────────────────────────────────────
def _all_general():
    pool = []
    for qs in QUESTION_BANK.values():
        pool.extend(qs)
    return pool


def _get_role_pool(role: str, categories: list, difficulty: str) -> list:
    """Mix role-specific + general questions."""
    role_qs   = list(ROLE_QUESTIONS.get(role, []))
    general   = _all_general()

    # Filter by category
    if categories and "all" not in categories:
        role_qs = [q for q in role_qs if q.get("category") in categories]
        general = [q for q in general if q.get("category") in categories]

    # Filter by difficulty
    if difficulty and difficulty != "mixed":
        role_qs = [q for q in role_qs if q.get("difficulty") == difficulty] or role_qs
        general = [q for q in general if q.get("difficulty") == difficulty] or general

    # Mix: 70% role-specific, 30% general
    random.shuffle(role_qs)
    random.shuffle(general)
    return role_qs + general


# ── GET /roles ────────────────────────────────────────────────
@question_bp.route("/roles", methods=["GET"])
def get_roles():
    return jsonify({"roles": ROLES}), 200


# ── GET list ─────────────────────────────────────────────────
@question_bp.route("", methods=["GET"])
def get_questions():
    role       = request.args.get("role", "").lower().replace(" ", "_")
    category   = request.args.get("category", "all").lower()
    difficulty = request.args.get("difficulty", "all").lower()
    count      = min(int(request.args.get("count", 5)), 20)
    shuffle    = request.args.get("shuffle", "true").lower() == "true"
    categories = [c.strip() for c in category.split(",")] if category != "all" else ["all"]

    if role and role in ROLE_QUESTIONS:
        pool = _get_role_pool(role, categories, difficulty)
    else:
        pool = _all_general()
        if "all" not in categories:
            pool = [q for q in pool if q.get("category") in categories]
        if difficulty not in ("all", "mixed"):
            pool = [q for q in pool if q.get("difficulty") == difficulty] or pool

    if shuffle:
        random.shuffle(pool)

    return jsonify({
        "questions": pool[:count],
        "total":     len(pool),
        "returned":  min(count, len(pool)),
        "role":      role or "general",
    }), 200


# ── GET single ────────────────────────────────────────────────
@question_bp.route("/<question_id>", methods=["GET"])
def get_question(question_id):
    all_qs = _all_general()
    for rqs in ROLE_QUESTIONS.values():
        all_qs.extend(rqs)
    for q in all_qs:
        if q["id"] == question_id:
            return jsonify({"question": q}), 200
    return jsonify({"error": "Question not found"}), 404


# ── GET categories ────────────────────────────────────────────
@question_bp.route("/categories", methods=["GET"])
def get_categories():
    return jsonify({
        "categories": list(QUESTION_BANK.keys()),
        "counts":     {k: len(v) for k, v in QUESTION_BANK.items()},
        "roles":      ROLES,
        "role_counts": {k: len(v) for k, v in ROLE_QUESTIONS.items()},
    }), 200
