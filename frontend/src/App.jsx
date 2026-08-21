import { useEffect, useState } from "react";

import { submitQuery } from "./api/queryApi";

import Header from "./components/Header";
import QueryInput from "./components/QueryInput";
import LoadingState from "./components/LoadingState";
import ConversationHistory from "./components/ConversationHistory";
import ClarificationCard from "./components/ClarificationCard";
import AnswerCard from "./components/AnswerCard";
import SqlCard from "./components/SqlCard";
import ResultsTable from "./components/ResultsTable";
import EmptyState from "./components/EmptyState";
import ErrorCard from "./components/ErrorCard";

import ExamplePrompts from "./components/ExamplePrompts";
import SchemaExplorer from "./components/SchemaExplorer";
import QueryMetadata from "./components/QueryMetadata";
import WelcomeCard from "./components/WelcomeCard";


function App() {
  const [question, setQuestion] = useState("");

  const [conversationId, setConversationId] = useState(null);

  const [response, setResponse] = useState(null);

  const [history, setHistory] = useState([]);

  const [loading, setLoading] = useState(false);

  const [latencyMs, setLatencyMs] = useState(null);

  const [darkMode, setDarkMode] = useState(() => {
    return localStorage.getItem("theme") === "dark";
  });


  const clarificationMode =
    response?.status === "clarification_needed";


  // ---------------------------------------------------------
  // Theme handling
  // ---------------------------------------------------------

  useEffect(() => {
    document.documentElement.classList.toggle("dark", darkMode);

    localStorage.setItem(
      "theme",
      darkMode ? "dark" : "light"
    );
  }, [darkMode]);


  // ---------------------------------------------------------
  // Submit question
  // ---------------------------------------------------------

  async function handleSubmit(event) {
    event.preventDefault();

    const trimmedQuestion = question.trim();

    if (!trimmedQuestion || loading) {
      return;
    }


    // Add user's question to local conversation history
    setHistory((previous) => [
      ...previous,
      {
        type: "user",
        text: trimmedQuestion,
      },
    ]);


    setQuestion("");

    setLoading(true);

    setLatencyMs(null);


    const startTime = performance.now();


    try {
      const data = await submitQuery({
        question: trimmedQuestion,
        conversationId,
      });


      const endTime = performance.now();

      setLatencyMs(endTime - startTime);


      setResponse(data);


      // Keep the conversation ID returned by backend.
      // This is what allows clarification follow-ups.
      if (data.conversation_id) {
        setConversationId(
          data.conversation_id
        );
      }


      // -----------------------------------------------------
      // Clarification response
      // -----------------------------------------------------

      if (
        data.status ===
        "clarification_needed"
      ) {
        setHistory((previous) => [
          ...previous,
          {
            type: "assistant",
            text:
              data.clarification_question ||
              "I need some clarification before generating SQL.",
          },
        ]);
      }


      // -----------------------------------------------------
      // Answered response
      // -----------------------------------------------------

      if (data.status === "answered") {
        setHistory((previous) => [
          ...previous,
          {
            type: "assistant",
            text:
              data.answer ||
              "The query completed successfully.",
          },
        ]);
      }


      // -----------------------------------------------------
      // Error response
      // -----------------------------------------------------

      if (data.status === "error") {
        setHistory((previous) => [
          ...previous,
          {
            type: "assistant",
            text:
              data.error ||
              "The request could not be completed.",
          },
        ]);
      }

    } catch (error) {
      const endTime = performance.now();

      setLatencyMs(endTime - startTime);


      const message =
        error.response?.data?.detail ||
        error.response?.data?.error ||
        "Something went wrong while contacting the API.";


      setResponse({
        status: "error",
        error: message,
      });


      setHistory((previous) => [
        ...previous,
        {
          type: "assistant",
          text: message,
        },
      ]);

    } finally {
      setLoading(false);
    }
  }


  // ---------------------------------------------------------
  // Start fresh conversation
  // ---------------------------------------------------------

  function startNewConversation() {
    setConversationId(null);

    setResponse(null);

    setQuestion("");

    setHistory([]);

    setLatencyMs(null);
  }


  // ---------------------------------------------------------
  // Example prompt selection
  // ---------------------------------------------------------

  function handleExampleSelect(example) {
    setQuestion(example);
  }


  // ---------------------------------------------------------
  // UI
  // ---------------------------------------------------------

  return (
    <main className="min-h-screen bg-slate-50 transition-colors dark:bg-slate-950">

      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 md:px-8 lg:py-10">

        {/* --------------------------------------------------
            Header
        -------------------------------------------------- */}

        <Header
          darkMode={darkMode}
          setDarkMode={setDarkMode}
        />


        {/* --------------------------------------------------
            Dashboard layout
        -------------------------------------------------- */}

        <div className="grid gap-6 xl:grid-cols-[300px_minmax(0,1fr)]">


          {/* ================================================
              LEFT SIDEBAR
          ================================================= */}

          <aside className="space-y-6">

            <ConversationHistory
              history={history}
              onNewConversation={
                startNewConversation
              }
            />

            <SchemaExplorer />

          </aside>


          {/* ================================================
              MAIN CONTENT
          ================================================= */}

          <section className="min-w-0 space-y-6">


            {/* ----------------------------------------------
                Example prompts
            ---------------------------------------------- */}

            <ExamplePrompts
              onSelect={handleExampleSelect}
            />


            {/* ----------------------------------------------
                Query box
            ---------------------------------------------- */}

            <QueryInput
              question={question}
              setQuestion={setQuestion}
              loading={loading}
              onSubmit={handleSubmit}
              clarificationMode={
                clarificationMode
              }
            />


            {/* ----------------------------------------------
                Welcome / landing card
            ---------------------------------------------- */}

            {!response && !loading && (
              <WelcomeCard />
            )}


            {/* ----------------------------------------------
                Loading
            ---------------------------------------------- */}

            {loading && (
              <LoadingState />
            )}


            {/* ----------------------------------------------
                Response rendering
            ---------------------------------------------- */}

            {!loading && response && (
              <>

                {/* ==========================================
                    CLARIFICATION
                ========================================== */}

                {response.status ===
                  "clarification_needed" && (
                  <>
                    <QueryMetadata
                      rowCount={null}
                      latencyMs={latencyMs}
                      status={response.status}
                    />

                    <ClarificationCard
                      question={
                        response.clarification_question
                      }
                    />
                  </>
                )}


                {/* ==========================================
                    ANSWERED
                ========================================== */}

                {response.status ===
                  "answered" && (
                  <>

                    {/* Query metadata */}

                    <QueryMetadata
                      rowCount={
                        response.row_count
                      }
                      latencyMs={latencyMs}
                      status={response.status}
                    />


                    {/* Natural-language answer */}

                    <AnswerCard
                      answer={response.answer}
                      rowCount={
                        response.row_count
                      }
                    />


                    {/* Generated SQL */}

                    {response.sql_query && (
                      <SqlCard
                        sql={
                          response.sql_query
                        }
                        explanation={
                          response.sql_explanation
                        }
                      />
                    )}


                    {/* Results table or empty state */}

                    {response.rows?.length >
                    0 ? (
                      <ResultsTable
                        rows={response.rows}
                        truncated={
                          response.truncated
                        }
                      />
                    ) : (
                      <EmptyState />
                    )}

                  </>
                )}


                {/* ==========================================
                    ERROR
                ========================================== */}

                {response.status ===
                  "error" && (
                  <>
                    <QueryMetadata
                      rowCount={null}
                      latencyMs={latencyMs}
                      status={response.status}
                    />

                    <ErrorCard
                      message={
                        response.error
                      }
                    />
                  </>
                )}

              </>
            )}

          </section>

        </div>


        {/* --------------------------------------------------
            Footer
        -------------------------------------------------- */}

        <footer className="mt-12 border-t border-slate-200 py-6 text-center text-xs text-slate-400 dark:border-slate-800 dark:text-slate-500">

          Text-to-SQL Clarifier
          {" · "}
          Schema-grounded SQL
          {" · "}
          Read-only execution

        </footer>

      </div>

    </main>
  );
}

export default App;