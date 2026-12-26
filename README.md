
# Interactive Neural Network Simulator

## Project Overview

The Interactive Neural Network Simulator is an educational scientific web application designed to demonstrate how interconnected neurons communicate and influence each other's activity.

The application will use the Leaky Integrate-and-Fire (LIF) neuron model to simulate a small biological neural network with adjustable excitatory and inhibitory synaptic connections.

Unlike a single-neuron simulation, this project will focus on the interactions between neurons and the emergence of network-level activity.

## Project Goals

- Demonstrate how neurons communicate through synaptic connections.
- Explore the effects of excitation and inhibition on neuronal activity.
- Investigate how synaptic strength influences spike propagation.
- Provide an interactive and accessible neuroscience learning environment.
- Practice AI-assisted software development using a README-driven approach.

## Scientific Background

Neurons communicate through electrical and chemical signals. When a neuron's membrane potential reaches a firing threshold, it generates an action potential.

Synaptic connections can influence the activity of other neurons:

- Excitatory connections increase the likelihood of neuronal firing.
- Inhibitory connections decrease the likelihood of neuronal firing.

The Leaky Integrate-and-Fire model provides a simplified mathematical representation of neuronal activity.

In this model, the membrane potential changes over time according to external input, synaptic input, and passive leakage toward the resting potential.

When the firing threshold is reached, a spike is recorded and the membrane potential is reset.

The simulation is intended for educational purposes and does not reproduce the full biological complexity of real neurons.

## Network Architecture

The initial network will contain three interconnected neurons:

| Neuron | Role |
|--------|------|
| Neuron A | Input neuron receiving external stimulation |
| Neuron B | Intermediate neuron receiving excitatory input from Neuron A |
| Neuron C | Output neuron receiving excitatory and inhibitory synaptic input |

The network will include three adjustable connections:

- Neuron A to Neuron B: excitatory.
- Neuron B to Neuron C: excitatory.
- Neuron A to Neuron C: inhibitory.

A synaptic weight of zero will disable the corresponding connection.

## Neuron Model

Each neuron will use the following default parameters:

| Parameter | Default value |
|-----------|---------------|
| Resting potential | -70 mV |
| Firing threshold | -55 mV |
| Reset potential | -70 mV |
| Membrane time constant | 10 ms |
| Membrane resistance | 1 MOhm |
| Simulation time step | 1 ms |

The membrane potential will be updated using the Euler method.

External stimulation will be applied to Neuron A.

Synaptic connections will be modeled as instantaneous voltage changes in the receiving neuron, applied one simulation time step after a presynaptic spike.

Positive synaptic weights will represent excitatory connections, while negative weights will represent inhibitory connections.

All neurons will be updated synchronously to avoid results that depend on the order in which neurons are processed.

## Planned Features

### 1. Interactive Network Visualization

The application should display a graphical representation of the three neurons and their synaptic connections.

- Excitatory connections should be displayed in green.
- Inhibitory connections should be displayed in red.
- Connection strength should be represented visually.
- Each neuron should have a distinct color.

### 2. Adjustable Simulation Parameters

Users should be able to modify:

- External stimulation intensity.
- Excitatory synaptic weights.
- Inhibitory synaptic weights.
- Simulation duration.

The interface should include sliders, numerical values, a Run Simulation button, and a Reset Parameters button.

### 3. Simulation Presets

The application should provide predefined configurations demonstrating:

- Strong excitation.
- Strong inhibition.
- Combined excitation and inhibition.
- Disconnected neurons.

Users should also be able to create custom configurations.

### 4. Membrane Potential Visualization

The application should display membrane potential graphs for all three neurons.

Each graph should include:

- Time in milliseconds.
- Membrane potential in millivolts.
- Firing threshold.
- Spike event markers.
- A consistent color representing each neuron.

The application should explain why the simplified LIF model does not display the complete biological action potential waveform.

### 5. Spike Raster Plot

A raster plot should display the spike times of all three neurons on a shared time axis.

This visualization should help users investigate:

- Spike propagation.
- Temporal relationships between neurons.
- Changes in network activity.
- Effects of excitatory and inhibitory connections.

### 6. Network Activity Statistics

The application should calculate and display the following statistics for each neuron:

- Total number of spikes.
- Firing rate in Hz.
- Mean membrane potential.
- Mean interspike interval.

Undefined statistics, such as the mean interspike interval for neurons with fewer than two spikes, should be displayed as N/A.

### 7. Data Export

Users should be able to download simulation results as a CSV file containing:

- Simulation time.
- Membrane potential of each neuron.
- Spike events for each neuron.

### 8. Scientific Explanations

The website should include accessible explanations of:

- Neuronal communication.
- The Leaky Integrate-and-Fire model.
- Excitatory and inhibitory synapses.
- Synaptic weights.
- Spike propagation.
- Interpretation of simulation results.

## User Interface Requirements

The application should have a modern, responsive, dark-themed interface.

The interface should include:

- A clear project title and introduction.
- An interactive network diagram.
- A simulation control panel.
- Membrane potential graphs.
- A spike raster plot.
- Activity statistics.
- Scientific explanations.
- A CSV download option.

The application should be easy to use without requiring prior programming knowledge.

## Technical Requirements

The project should use:

- Python for the simulation and scientific calculations.
- Flask for the web application.
- Matplotlib for scientific visualizations.
- HTML and CSS for the user interface.
- JavaScript for interactive interface elements.
- pytest for automated testing.
- Git and GitHub for version control.

The application should run locally without requiring external API services or a database.

All required third-party Python packages should be listed in a requirements.txt file.

The project should support Python 3.14 and provide clear installation and execution instructions.

## Planned Project Structure

```text
interactive-neural-network-simulator/
│
├── app.py
├── simulation.py
├── test_simulation.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── templates/
│   └── index.html
│
└── static/
    ├── style.css
    └── script.js
```

The simulation logic should be separated from the web application to improve readability, maintainability, and testability.

## Input Validation

The application should validate all user inputs.

Invalid or unsupported parameter values should produce clear error messages rather than application crashes.

Simulation duration and parameter ranges should be limited to reasonable values to prevent excessive computational workloads.

## Automated Testing

Automated tests should verify:

- Resting membrane potential.
- Membrane leakage.
- Responses to external stimulation.
- Spike generation and voltage reset.
- Excitatory synaptic effects.
- Inhibitory synaptic effects.
- Disabled synaptic connections.
- Synaptic transmission timing.
- Simulation output consistency.
- Activity statistics.
- Invalid input handling.
- CSV export.

## Expected Behavior

The application should demonstrate that:

- Without stimulation, neurons remain at their resting potential.
- Sufficient external stimulation can generate spikes in Neuron A.
- Excitatory connections can promote firing in downstream neurons.
- Inhibitory connections can reduce downstream neuronal activity.
- Changing synaptic weights can modify network activity.
- Disabling connections prevents synaptic transmission through those connections.

## AI-Assisted Development

This project is developed as part of Day 08 of the Python programming course.

The development process follows a README-driven AI-assisted approach:

1. Define the project requirements in this README.
2. Ask an AI assistant to generate the application based on these requirements.
3. Run and evaluate the generated code.
4. Identify problems and request improvements.
5. Test the application and refine its functionality.
6. Request independent peer reviews.
7. Respond to feedback and improve the project.

The initial project requirements were developed through a discussion with ChatGPT before generating the application code.

The development process, AI interactions, testing results, and subsequent improvements will be documented as the project progresses.

## Peer Review

One or two fellow students will be invited to review the application using only the information available in this repository.

Reviewers will be encouraged to open GitHub Issues if they encounter problems, unclear instructions, or opportunities for improvement.

Feedback and corresponding project updates will be documented here.

## Project Status

Initial planning and requirements definition.

Application implementation, testing, installation instructions, and peer review will be added during the next development stages.

## Author

Shir Zivav

Python Programming Course - Day 08
