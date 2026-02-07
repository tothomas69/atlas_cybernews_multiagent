from crewai import LLM
from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai_tools import FileReadTool
from atlas.tools.resilient_tools import (
    ResilientSerperTool,
    ResilientScrapeTool,
    ResilientRedditTool,
    ResilientBlueskyTool,
)

@CrewBase
class AtlasCrew:
    """ATLAS - Aggregated Threat Learning & Analysis System"""
    @agent
    def cybersecurity_news_analyst(self) -> Agent:
        # @agent is a decorator, not just a label.
        # It wraps this function at runtime so CrewAI can detect it,
        # register it as an agent factory, and wire it into the crew lifecycle.
        # Without this decorator, this would be an ordinary method that simply
        # returns an Agent, and CrewAI would not automatically discover or manage it.
        return Agent(
            config=self.agents_config["cybersecurity_news_analyst"],
            tools=[ResilientSerperTool(n_results=2)],
            reasoning=False,
            max_reasoning_attempts=None,
            inject_date=True,
            allow_delegation=False,
            max_iter=3,  # Reduced from 5
            max_rpm=None,
            max_execution_time=90,  # Reduced from 120
            llm=LLM(
                model="openai/gpt-4o-mini",
                temperature=0.7,
            ),
        )
    @agent
    def social_media_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config["social_media_analyst"],
            tools=[ResilientRedditTool(), ResilientBlueskyTool()],
            reasoning=False,
            max_reasoning_attempts=None,
            inject_date=True,
            allow_delegation=False,
            max_iter=5,
            max_rpm=None,
            max_execution_time=120,
            llm=LLM(
                model="openai/gpt-4o-mini",
                temperature=0.7,
            ),
        )

    @agent
    def threat_intelligence_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config["threat_intelligence_analyst"],
            tools=[ResilientSerperTool(n_results=2)],
            reasoning=False,
            max_reasoning_attempts=None,
            inject_date=True,
            allow_delegation=False,
            max_iter=3,  # Reduced from 5
            max_rpm=None,
            max_execution_time=90,  # Reduced from 120
            llm=LLM(
                model="openai/gpt-4o-mini",
                temperature=0.7,
            ),
        )

    @agent
    def rss_cache_manager(self) -> Agent:
        return Agent(
            config=self.agents_config["rss_cache_manager"],
            tools=[ResilientScrapeTool()],
            reasoning=False,
            max_reasoning_attempts=None,
            inject_date=True,
            allow_delegation=False,
            max_iter=20,  # Enough iterations to scrape multiple feeds
            max_rpm=None,
            max_execution_time=300,  # 5 min — scraping many feeds takes time
            llm=LLM(
                model="openai/gpt-4o-mini",
                temperature=0.7,
            ),
        )

    @agent
    def local_cache_search_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["local_cache_search_agent"],
            tools=[FileReadTool()],
            reasoning=False,
            max_reasoning_attempts=None,
            inject_date=True,
            allow_delegation=False,
            max_iter=5,  # Reduced from 10
            max_rpm=None,
            max_execution_time=120,  # Reduced from 180
            llm=LLM(
                model="openai/gpt-4o-mini",
                temperature=0.7,
            ),
        )

    @agent
    def intelligence_report_synthesizer(self) -> Agent:
        return Agent(
            config=self.agents_config["intelligence_report_synthesizer"],
            tools=[],
            reasoning=False,
            max_reasoning_attempts=None,
            inject_date=True,
            allow_delegation=False,
            max_iter=8,  # Reduced from 15
            max_rpm=None,
            max_execution_time=180,  # Reduced from 300
            llm=LLM(
                model="openai/gpt-4o-mini",
                temperature=0.7,
            ),
        )

    # Task retreives the Top 3 cybersecurity news articles about {query_topic} from live sources
    # responses prioritized over comprehensive analysis.

    @task
    def smart_cybersecurity_news_analysis(self) -> Task:
        # @task is a decorator, not just a label.
        # It wraps this function at runtime so CrewAI can detect it,
        # register it as a task factory, and wire it into the crew lifecycle.
        # Without this decorator, this would be an ordinary method that simply
        # returns a Task and CrewAI would not automatically discover or manage it.
        return Task(
            # Loads the task’s description, expected output, and behavior
            # from your external tasks configuration /config/tasks.yaml
            config=self.tasks_config["smart_cybersecurity_news_analysis"],
            markdown=False,
            # Disables Markdown formatting in the task’s output.
            # The task result will be returned as plain text.

        )
    
    @task
    def social_media_analysis(self) -> Task:
        return Task(
            config=self.tasks_config["social_media_analysis"],
            markdown=False,
        )

    @task
    def update_rss_cache(self) -> Task:
        return Task(
            config=self.tasks_config["update_rss_cache"],
            markdown=False,
            
            
        )
    
    @task
    def gather_threat_intelligence_data(self) -> Task:
        return Task(
            config=self.tasks_config["gather_threat_intelligence_data"],
            markdown=False,
            
            
        )
    
    @task
    def rss_cache_search(self) -> Task:
        return Task(
            config=self.tasks_config["rss_cache_search"],
            markdown=False,
            
            
        )
    
    @task
    def final_intelligence_synthesis_report(self) -> Task:
        return Task(
            config=self.tasks_config["final_intelligence_synthesis_report"],
            markdown=False,
            
            
        )
    

    @crew
    def crew(self) -> Crew:
        """Creates the ATLAS threat intelligence crew"""
        return Crew(
            agents=self.agents,  # Automatically created by the @agent decorator
            tasks=self.tasks,  # Automatically created by the @task decorator
            process=Process.sequential,
            verbose=True,
            max_rpm=30,
            chat_llm=LLM(model="openai/gpt-4o-mini"),
        )


