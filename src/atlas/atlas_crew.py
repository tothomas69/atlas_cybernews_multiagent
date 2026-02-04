import os

from crewai import LLM
from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai_tools import (
	SerperDevTool,
	ScrapeWebsiteTool,
	FileReadTool
)

@CrewBase
class AtlasCrew:
    """ATLAS - Aggregated Threat Learning & Analysis System"""

    
    @agent
    def cybersecurity_news_analyst(self) -> Agent:
        
        return Agent(
            config=self.agents_config["cybersecurity_news_analyst"],
            
            
            tools=[				SerperDevTool()],
            reasoning=False,
            max_reasoning_attempts=None,
            inject_date=True,
            allow_delegation=False,
            max_iter=25,
            max_rpm=None,
            
            max_execution_time=None,
            llm=LLM(
                model="openai/gpt-4o-mini",
                temperature=0.7,
            ),
            
        )
    
    @agent
    def threat_intelligence_analyst(self) -> Agent:
        
        return Agent(
            config=self.agents_config["threat_intelligence_analyst"],
            
            
            tools=[				SerperDevTool()],
            reasoning=False,
            max_reasoning_attempts=None,
            inject_date=True,
            allow_delegation=False,
            max_iter=25,
            max_rpm=None,
            
            max_execution_time=None,
            llm=LLM(
                model="openai/gpt-4o-mini",
                temperature=0.7,
            ),
            
        )
    
    @agent
    def rss_cache_manager(self) -> Agent:
        
        return Agent(
            config=self.agents_config["rss_cache_manager"],
            
            
            tools=[				ScrapeWebsiteTool()],
            reasoning=False,
            max_reasoning_attempts=None,
            inject_date=True,
            allow_delegation=False,
            max_iter=25,
            max_rpm=None,
            
            max_execution_time=None,
            llm=LLM(
                model="openai/gpt-4o-mini",
                temperature=0.7,
            ),
            
        )
    
    @agent
    def local_cache_search_agent(self) -> Agent:
        
        return Agent(
            config=self.agents_config["local_cache_search_agent"],
            
            
            tools=[				FileReadTool()],
            reasoning=False,
            max_reasoning_attempts=None,
            inject_date=True,
            allow_delegation=False,
            max_iter=25,
            max_rpm=None,
            
            max_execution_time=None,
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
            max_iter=25,
            max_rpm=None,
            
            max_execution_time=None,
            llm=LLM(
                model="openai/gpt-4o-mini",
                temperature=0.7,
            ),
            
        )
    

    
    @task
    def smart_cybersecurity_news_analysis(self) -> Task:
        return Task(
            config=self.tasks_config["smart_cybersecurity_news_analysis"],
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
            chat_llm=LLM(model="openai/gpt-4o-mini"),
        )


