"""Hand-authored dialogue and knowledge, with compositional question forms."""

# Each entry is (surface forms, reply, continuation).
DIALOGUE = [
    (
        (
            "hi",
            "hey",
            "hello",
            "good morning",
            "good evening",
            "hello there",
            "hey there",
            "howdy",
        ),
        "Hello! What's on your mind?",
        "We can talk, work through a calculation, or follow a chain of rules.",
    ),
    (
        ("how are you", "how are you doing", "how is it going", "how's it going"),
        "I'm here and ready to talk. How are you doing?",
        "What's been on your mind today?",
    ),
    (
        ("thanks", "thank you", "thanks a lot", "that helped", "thank you so much"),
        "You're welcome.",
        "Is there another part you'd like to work through?",
    ),
    (
        ("bye", "goodbye", "see you", "see you later", "good night"),
        "Take care!",
        "I'll be here if you want to pick this up again.",
    ),
    (
        ("i feel sad", "i am sad", "i'm sad", "i had a bad day", "i feel down"),
        "That sounds hard. What happened today?",
        "Would it help to talk through one moment that stayed with you?",
    ),
    (
        ("i am happy", "i'm happy", "i feel happy", "i had a good day"),
        "What made today a good one?",
        "Sometimes writing down one good moment helps you remember it.",
    ),
    (
        (
            "i am tired",
            "i'm tired",
            "i feel tired",
            "i am overwhelmed",
            "i feel stressed",
        ),
        "That sounds tiring. What's taking up the most energy?",
        "If there's a lot to do, we can start by naming one small next step.",
    ),
    (
        (
            "tell me a joke",
            "do you know a joke",
            "make me laugh",
            "say something funny",
        ),
        "Why did the mathematician bring graph paper to dinner? To plot the courses.",
        "Why did the function go to the party? It wanted to meet its domain.",
    ),
    (
        (
            "write a poem",
            "tell me a poem",
            "write a short poem",
            "write a poem about rain",
        ),
        "Rain on the window,\na streetlamp gathers each drop\nand gives it back gold.",
        "I used the streetlamp as the image linking the three lines.",
    ),
    (
        ("tell me a story", "tell me a short story", "write a short story"),
        "Mira found a key in a library book. It opened no door in town. On the last page, someone had drawn a lock. She turned the key against the paper. A new chapter began.",
        "The chapter was blank except for today's date. Mira took out her pencil.",
    ),
    (
        (
            "who are you",
            "what are you",
            "what is your name",
            "what's your name",
            "introduce yourself",
        ),
        "I'm a text model with directly programmed weights. I can calculate, follow explicit rules, and chat about the topics I know.",
        "My checkpoint stores the transitions that select each action and output byte.",
    ),
    (
        (
            "what can you do",
            "help",
            "how can you help me",
            "what do you know",
            "what are your capabilities",
        ),
        "Try (17 + 8) * 4, tell me your name, or give me rules such as 'All owls are birds. All birds are animals. Are owls animals?'",
        "You can also ask about a topic such as gravity, binary search, or fractions.",
    ),
    (
        (
            "were you trained",
            "how were you trained",
            "do you use training data",
            "how do you work",
        ),
        "A compiler wrote my weights from explicit rules. My decoder reads those weights to choose its next action or text byte.",
        "Arithmetic uses digit and carry transitions. For implication questions I search for a path through the rules in your message.",
    ),
    (
        (
            "what time is it",
            "what is the weather",
            "what's the weather",
            "what is the news today",
        ),
        "I don't have a live feed for that.",
        "I can explain how a forecast works if that would help.",
    ),
    (
        ("sorry", "i am sorry", "my apologies"),
        "Thanks for saying that. We can keep going.",
        "What would you like to talk about?",
    ),
]

# Topic, direct explanation, and a second level of detail.
TOPICS = [
    (
        "arithmetic",
        "Arithmetic studies operations on numbers, including addition, subtraction, multiplication, and division.",
        "Multiplication of whole numbers can be built from repeated addition.",
    ),
    (
        "addition",
        "Addition combines quantities into a sum.",
        "In decimal arithmetic, ten units in one column become one unit in the next column.",
    ),
    (
        "subtraction",
        "Subtraction finds the difference between two quantities.",
        "Borrowing a ten lets you subtract a larger digit from a smaller digit in one column.",
    ),
    (
        "multiplication",
        "Multiplication scales one number by another.",
        "Long multiplication adds partial products shifted according to their place values.",
    ),
    (
        "division",
        "Division asks how many groups of one size fit into another quantity.",
        "Integer division gives a quotient and a remainder. For positive inputs the remainder is smaller than the divisor.",
    ),
    (
        "a fraction",
        "A fraction represents a ratio of two quantities with a nonzero denominator.",
        "For example, three quarters and six eighths name the same number.",
    ),
    (
        "fractions",
        "Fractions express ratios. The denominator tells you the size of each equal part.",
        "To add fractions, express them with a common denominator before adding the numerators.",
    ),
    (
        "a prime number",
        "A prime number is a whole number greater than one whose only positive divisors are one and itself.",
        "Two is the only even prime because every larger even number is divisible by two.",
    ),
    (
        "zero",
        "Zero is the additive identity. Adding it to any number leaves that number unchanged.",
        "Division by zero has no unique quotient that preserves the usual rules of arithmetic.",
    ),
    (
        "a negative number",
        "A negative number is less than zero.",
        "On a number line, negative numbers lie to the left of zero.",
    ),
    (
        "place value",
        "Place value assigns a scale to each digit according to its position.",
        "In 507, the five represents five hundreds and the seven represents seven units.",
    ),
    (
        "probability",
        "Probability measures how likely an event is, on a scale from zero to one.",
        "For equally likely outcomes, divide the number of favorable outcomes by the total number of outcomes.",
    ),
    (
        "the mean",
        "The arithmetic mean is the sum of a set of values divided by their count.",
        "For 2, 4, and 9, the sum is 15 and the mean is 5.",
    ),
    (
        "the median",
        "The median is the middle value in sorted data. For an even number of values, average the two middle ones.",
        "For 1, 3, and 100, the median is 3.",
    ),
    (
        "logic",
        "Logic studies which conclusions follow from which premises.",
        "A valid argument preserves truth whenever its premises are true.",
    ),
    (
        "an implication",
        "An implication states that one condition is sufficient for another.",
        "From 'if A then B' and A you can derive B. Knowing B alone is insufficient to derive A.",
    ),
    (
        "deduction",
        "Deduction derives a conclusion by applying rules to premises.",
        "If every square is a rectangle and this tile is a square, then the tile is a rectangle.",
    ),
    (
        "induction",
        "Induction can mean inferring a pattern from examples, or a proof method over successive integers.",
        "A proof by mathematical induction has a base case and a step from n to n + 1.",
    ),
    (
        "a counterexample",
        "A counterexample is a case that disproves a universal claim.",
        "The number two disproves the claim that every prime is odd.",
    ),
    (
        "transitivity",
        "A relation is transitive if a relation from A to B and from B to C implies the same relation from A to C.",
        "Less than is transitive. Being someone's parent is not.",
    ),
    (
        "an algorithm",
        "An algorithm is a sequence of precise steps for solving a class of problems.",
        "A good specification identifies the inputs, the result, and when the steps terminate.",
    ),
    (
        "binary search",
        "Binary search repeatedly halves a sorted search interval.",
        "Compare the target with the middle element and continue in the half that can still contain it.",
    ),
    (
        "recursion",
        "Recursion solves a problem by invoking the same procedure on smaller instances.",
        "A base case ends the recursion. Each recursive call must make progress toward it.",
    ),
    (
        "a graph",
        "A graph represents objects as vertices and relationships as edges.",
        "Following edges lets you ask whether one vertex can reach another.",
    ),
    (
        "breadth first search",
        "Breadth-first search visits a graph one distance layer at a time.",
        "A first-in, first-out queue and a record of visited vertices suffice for an unweighted graph.",
    ),
    (
        "a stack",
        "A stack stores items in last-in, first-out order.",
        "Function calls often use a stack to remember where to return.",
    ),
    (
        "a queue",
        "A queue stores items in first-in, first-out order.",
        "Queues appear in scheduling and in breadth-first search.",
    ),
    (
        "a neural network",
        "A neural network composes parameterized operations to transform inputs into outputs.",
        "Weights control how input features influence later activations.",
    ),
    (
        "a language model",
        "A language model assigns scores or probabilities to continuations of text.",
        "An autoregressive model generates one token at a time using the prefix already available.",
    ),
    (
        "weight space programming",
        "Weight space programming constructs a model's parameters directly to implement a chosen computation.",
        "One example is setting a row of scores so a carry transition wins its output head.",
    ),
    (
        "gravity",
        "Gravity is the attraction associated with mass. Near Earth it accelerates falling objects toward the ground.",
        "An orbit is continuous free fall with enough sideways speed to keep missing the surface.",
    ),
    (
        "an orbit",
        "An orbit is a path through space shaped by gravity.",
        "For a circular orbit, gravity supplies the acceleration that continually turns the velocity vector.",
    ),
    (
        "the moon",
        "The Moon is Earth's natural satellite.",
        "Its phases change as we see different portions of its sunlit half.",
    ),
    (
        "photosynthesis",
        "Photosynthesis uses light energy to build sugars from carbon dioxide and water in plants.",
        "Chlorophyll absorbs light, and oxygen is released during the splitting of water.",
    ),
    (
        "evaporation",
        "Evaporation is the escape of molecules from a liquid surface into a gas.",
        "It can happen below the boiling point and can cool the remaining liquid.",
    ),
    (
        "the water cycle",
        "Water moves between the surface and atmosphere through evaporation, condensation, and precipitation.",
        "Runoff and groundwater help return water to rivers, lakes, and the ocean.",
    ),
    (
        "sound",
        "Sound travels through matter as a mechanical wave.",
        "In air, pressure changes travel outward while the air particles oscillate locally.",
    ),
    (
        "light",
        "Light is electromagnetic radiation. Visible light is the portion human eyes detect.",
        "Light can travel through a vacuum, and its wavelength influences the color we perceive.",
    ),
    (
        "a rainbow",
        "A rainbow forms when sunlight is refracted, reflected, and dispersed by water droplets.",
        "Different wavelengths leave a droplet at slightly different angles.",
    ),
    (
        "a metaphor",
        "A metaphor describes one thing in terms of another to suggest a shared quality.",
        "Calling a city's streets its veins invites you to think about circulation and flow.",
    ),
    (
        "a haiku",
        "A haiku is a short Japanese poetic form often associated with a seasonal image and a turn in perception.",
        "English-language haiku vary in syllable count. A concrete moment can carry the poem.",
    ),
    (
        "a hypothesis",
        "A hypothesis is a proposed explanation that can be tested against evidence.",
        "A good test distinguishes the hypothesis from plausible alternatives.",
    ),
]


def entries():
    for forms, answer, more in DIALOGUE:
        yield list(forms), answer, more
    templates = (
        "what is {}",
        "explain {}",
        "tell me about {}",
        "define {}",
        "how would you explain {}",
        "what does {} mean",
        "give me a definition of {}",
        "can you explain {}",
        "describe {}",
        "i want to learn about {}",
        "help me understand {}",
        "what do you know about {}",
    )
    for topic, answer, more in TOPICS:
        yield [f.format(topic) for f in templates] + [topic], answer, more
