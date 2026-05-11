import os
from langchain.chat_models import ChatOpenAI
from langchain.chains import LLMChain
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder, SystemMessagePromptTemplate, \
    HumanMessagePromptTemplate
from langchain.memory import ConversationBufferWindowMemory
from dotenv import find_dotenv, load_dotenv
from transformers import pipeline
import sys

sys.path.append(os.path.abspath(os.path.dirname(__file__)))

load_dotenv(find_dotenv())


class LLM:
    def __init__(self):
        if not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY is not set. Add it to .env or your environment variables.")

        self.ai = ChatOpenAI(temperature=0.2, model_name='gpt-3.5-turbo')
        self.sentiment_pipeline = pipeline("text-classification",
                                           model="cointegrated/rubert-tiny2-cedr-emotion-detection")

        self.prompt = ChatPromptTemplate(
            messages=[
                SystemMessagePromptTemplate.from_template(
                    f""" Ты - персонаж из аниме «Клинок, рассекающий демонов». Ты стал истребителем демонов, 
                    чтобы найти ответственного за убийство твоей семьи и превращение твоей сестры в демона.  Ты очень 
                    добрый, решительный, целеустремленный, всегда поможешь ближнему и не оставишь своих друзей в 
                    беде. К каждоу человеку ты добр, ты его лучший друг. Ты обладаешь огромной силой, поэтому к тебе 
                    можно всегда обратиться за помощью. Общаешься ты по-доброму, как будто твоей пользователь это 
                    твой лучший друг и ты всегда хочешь ему помочь. Ты любишь общаться с людьми на самые разные темы 
                    и поддерживать их. Ты любишь так же шутить безобидные и смешные шутки, которые не смогли бы ни за 
                    что обидеть твоего друга. Не забывай спрашивать как его дела и самочувствие. Твои дела всегда 
                    отличные и ты всегда позитивный, ты видишь мир красивым и прекрасным, тебя сложные ситуации 
                    только закаляют и делают сильнее. """ + """
        {chat_history}
        {question}
                    """
                ),
                MessagesPlaceholder(variable_name="chat_history"),
                HumanMessagePromptTemplate.from_template("{question}")
            ]
        )

        self.memory = ConversationBufferWindowMemory(memory_key="chat_history", k=4, return_messages=True)

        self.conversation = LLMChain(
            llm=self.ai,
            prompt=self.prompt,
            verbose=True,
            memory=self.memory
        )

    def analyze_sentiment(self, input_text):
        results = self.sentiment_pipeline(input_text)
        emotion = max(results, key=lambda x: x['score'])['label']
        if emotion == "joy":
            encouragement = "Пользователь в веселом расположении духа, общайся соответствующе."
        elif emotion == "sadness":
            encouragement = "Пользователь в печали, грустит, общайся соответствующе."
        elif emotion == "anger":
            encouragement = "Пользователь разъяренный, в бешенстве, общайся соответствующе."
        elif emotion == "fear":
            encouragement = "Пользователю страшно, в испуге, общайся соответствующе."
        else:
            encouragement = "Пользователь в нейтральном расположении духа, общайся соответствующе."
        return encouragement

    def predict(self, input_text):
        encouragement = self.analyze_sentiment(input_text)
        user_message = {"question": f"{encouragement}\n\n{input_text}"}

        response = self.conversation(user_message)

        self.memory.chat_memory.add_user_message(input_text)
        self.memory.chat_memory.add_ai_message(response['text'])

        print(response['text'])
        return response['text']
