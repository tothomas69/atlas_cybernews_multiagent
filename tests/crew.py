import os

from crewai import LLM
from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai_tools import (
	SerperDevTool,
	ScrapeWebsiteTool,
	FileReadTool,
	SerplyNewsSearchTool
)





@CrewBase
class AtlasCybersecurityIntelligenceCrew:
    """AtlasCybersecurityIntelligence crew"""

    
    @agent
    def email_triggered_cybersecurity_news_analyst(self) -> Agent:
        
        return Agent(
            config=self.agents_config["email_triggered_cybersecurity_news_analyst"],
            
            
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
    def null(self) -> Agent:
        
        return Agent(
            config=self.agents_config["null"],
            
            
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
    
    @agent
    def cybersecurity_fact_checker_cross_referencer(self) -> Agent:
        
        return Agent(
            config=self.agents_config["cybersecurity_fact_checker_cross_referencer"],
            
            
            tools=[				SerperDevTool(),
				ScrapeWebsiteTool()],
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
    def intelligence_qa_validator(self) -> Agent:
        
        return Agent(
            config=self.agents_config["intelligence_qa_validator"],
            
            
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
    
    @agent
    def foreign_malign_influence_analyst(self) -> Agent:
        
        return Agent(
            config=self.agents_config["foreign_malign_influence_analyst"],
            
            
            tools=[				SerperDevTool(),
				SerplyNewsSearchTool()],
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
    def information_operations_tracker(self) -> Agent:
        
        return Agent(
            config=self.agents_config["information_operations_tracker"],
            
            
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
    def multi_source_news_intelligence_analyst(self) -> Agent:
        
        return Agent(
            config=self.agents_config["multi_source_news_intelligence_analyst"],
            
            
            tools=[				SerplyNewsSearchTool()],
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
    def email_security_validator_parser(self) -> Agent:
        
        return Agent(
            config=self.agents_config["email_security_validator_parser"],
            
            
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
    
    @agent
    def cybersecurity_report_email_responder(self) -> Agent:
        
        return Agent(
            config=self.agents_config["cybersecurity_report_email_responder"],
            
            
            tools=[],
            reasoning=False,
            max_reasoning_attempts=None,
            inject_date=True,
            allow_delegation=False,
            max_iter=25,
            max_rpm=None,
            
            apps=[
                    "microsoft_outlook/send_email",
                    ],
            
            max_execution_time=None,
            llm=LLM(
                model="openai/gpt-4o-mini",
                temperature=0.7,
            ),
            
        )
    
    @agent
    def onedrive_archive_manager(self) -> Agent:
        
        return Agent(
            config=self.agents_config["onedrive_archive_manager"],
            
            
            tools=[],
            reasoning=False,
            max_reasoning_attempts=None,
            inject_date=True,
            allow_delegation=False,
            max_iter=25,
            max_rpm=None,
            
            apps=[
                    "microsoft_onedrive/upload_file",
                    
                    "microsoft_onedrive/list_files",
                    ],
            
            max_execution_time=None,
            llm=LLM(
                model="openai/gpt-4o-mini",
                temperature=0.7,
            ),
            
        )
    
    @agent
    def cybersecurity_intelligence_markdown_formatter(self) -> Agent:
        
        return Agent(
            config=self.agents_config["cybersecurity_intelligence_markdown_formatter"],
            
            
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
    def foreign_malign_influence_detection(self) -> Task:
        return Task(
            config=self.tasks_config["foreign_malign_influence_detection"],
            markdown=False,
            
            
        )
    
    @task
    def information_operations_monitoring(self) -> Task:
        return Task(
            config=self.tasks_config["information_operations_monitoring"],
            markdown=False,
            
            
        )
    
    @task
    def multi_source_news_intelligence(self) -> Task:
        return Task(
            config=self.tasks_config["multi_source_news_intelligence"],
            markdown=False,
            
            
        )
    
    @task
    def process_atlas_email_request(self) -> Task:
        return Task(
            config=self.tasks_config["process_atlas_email_request"],
            markdown=False,
            
            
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
    def cross_reference_fact_check(self) -> Task:
        return Task(
            config=self.tasks_config["cross_reference_fact_check"],
            markdown=False,
            
            
        )
    
    @task
    def final_intelligence_synthesis_report(self) -> Task:
        return Task(
            config=self.tasks_config["final_intelligence_synthesis_report"],
            markdown=False,
            
            
        )
    
    @task
    def final_qa_validation(self) -> Task:
        return Task(
            config=self.tasks_config["final_qa_validation"],
            markdown=False,
            
            
        )
    
    @task
    def generate_markdown_intelligence_report(self) -> Task:
        return Task(
            config=self.tasks_config["generate_markdown_intelligence_report"],
            markdown=False,
            
            
        )
    
    @task
    def archive_report_to_onedrive(self) -> Task:
        return Task(
            config=self.tasks_config["archive_report_to_onedrive"],
            markdown=False,
            
            
        )
    
    @task
    def send_intelligence_report_via_email(self) -> Task:
        return Task(
            config=self.tasks_config["send_intelligence_report_via_email"],
            markdown=False,
            
            
        )
    

    @crew
    def crew(self) -> Crew:
        """Creates the AtlasCybersecurityIntelligence crew"""
        return Crew(
            agents=self.agents,  # Automatically created by the @agent decorator
            tasks=self.tasks,  # Automatically created by the @task decorator
            process=Process.sequential,
            verbose=True,
            chat_llm=LLM(model="openai/gpt-4o-mini"),
        )


