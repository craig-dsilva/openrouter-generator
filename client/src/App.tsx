import { useState, useEffect } from "react";
import Layout from "./components/Layout/Layout";
import ModelSelector from "./components/ModelSelector/ModelSelector";
import Prompt from "./components/Prompt/Prompt";
import "./App.css";

const App = () => {
  const [models, setModels] = useState<[]>();
  const [model, setModel] = useState("");
  const [message, setMessage] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [keyAlert, setKeyAlert] = useState(false);
  const [imageFile, setImageFile] = useState("./blur.jpg");
  const [error, setError] = useState("");

  // Populates the model dropdown
  const fetchModels = async () => {
    try {
      const res = await fetch(
        "https://openrouter.ai/api/v1/models?output_modalities=image",
      );
      const data = await res.json();
      setModels(data.data);
    } catch (error) {
      console.error(error);
    }
  };

  const submitPrompt = async () => {
    try {
      const userApiKey = sessionStorage.getItem("userApiKey");
      if (!userApiKey) throw new Error("Please enter your API key");
      if (!model) throw new Error("Please select a model");
      if (!message) throw new Error("Empty prompt");
      const res = await fetch("http://localhost:8000/image", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-User-Api-Key": userApiKey,
        },
        body: JSON.stringify({ model, message }),
      });
      const data = await res.json();
      if (res.status === 402) throw new Error(data.error.message);
      const imageName = data.file_name.replace("./", "http://localhost:8000/");
      setImageFile(imageName);
      setMessage("");
    } catch (error) {
      console.error(error);
      setError(error instanceof Error ? error.message : "An error occurred");
      setTimeout(() => setError(""), 10000);
    }
  };

  const submitKey = (e: React.MouseEvent<HTMLButtonElement>) => {
    e.preventDefault();
    if (!apiKey) throw new Error("Please enter API key");
    sessionStorage.setItem("userApiKey", apiKey);
    setApiKey("");
    setKeyAlert(true);
    setTimeout(() => setKeyAlert(false), 3000);
  };

  useEffect(() => {
    fetchModels();
  }, []);

  return (
    <>
      <Layout>
        <p className="error">{error}</p>
        <ModelSelector
          models={models}
          selectedModel={model}
          handleModel={setModel}
          apiKey={apiKey}
          handleKey={setApiKey}
          submitKey={submitKey}
          keyAlert={keyAlert}
        />
        <Prompt
          message={message}
          handlePrompt={setMessage}
          submitPrompt={submitPrompt}
        />
        <img
          className="generated-image"
          src={imageFile}
          alt="Image generated will show here"
          width="256vw"
          height="256vh"
        />
      </Layout>
    </>
  );
};

export default App;
