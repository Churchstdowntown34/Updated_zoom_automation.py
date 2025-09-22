import java.util.Scanner;
import java.util.Random;

public class HangmanGame {

    public static void printHangman(int lives) {
        String[] hangmanStages = {
            """
             _______
             |     |
             |     😵
             |    /|\\
             |    / \\
             |
            _|_
            """,
            """
             _______
             |     |
             |     😵
             |    /|\\
             |    / 
             |
            _|_
            """,
            """
             _______
             |     |
             |     😵
             |    /|\\
             |    
             |
            _|_
            """,
            """
             _______
             |     |
             |     😵
             |    /|
             |    
             |
            _|_
            """,
            """
             _______
             |     |
             |     😵
             |     |
             |    
             |
            _|_
            """,
            """
             _______
             |     |
             |     😵
             |    
             |    
             |
            _|_
            """,
            """
             _______
             |     |
             |     
             |    
             |    
             |
            _|_
            """
        };

        System.out.println(hangmanStages[6 - lives]);
    }

    /**
     * @param args
     */
    public static void main(String[] args) {
        Scanner input = new Scanner(System.in);
        Random rand = new Random();

String[] wordList = {"banana", "chocolate", "keyboard", "sunshine", "developer", "coffee", "pancake",
"pizza", "icecream", "guitar", "soccer", "mountain", "ocean", "book", "movie", "game", "marshmallow","volcano", "vacuum", "unicorn", "dragon", "robot", "spaceship", "taco", "sushi", "pasta", "burger", "salad", "fruitcake", "donut", "boobies", "Bubble", "cupcake", "waffle", "cookie", "brownie", "cheesecake", "pudding", "jellybean", "lollipop", "candy", "cherry", "grape", "kiwi", "mango", "peach", "pear", "plum", "raspberry", "strawberry", "watermelon"};

// Hints for the words
final String[] hintList = {
    "🍌 A yellow fruit monkeys love",                         // banana  
    "🍫 Sweet and often found in bars",                      // chocolate  
    "⌨️ You're probably using one right now",                // keyboard  
    "☀️ The bright thing in the sky",                        // sunshine  
    "👩‍💻 A person who writes code",                          // developer  
    "☕ Addict fuel, often found in mugs",                   // coffee  
    "🥞 Breakfast flat and fluffy",                          // pancake  
    "🍕 A slice of cheesy happiness",                        // pizza  
    "🍦 Cold, creamy, and comes in many flavors",            // icecream  
    "🎸 Six strings and rock 'n roll",                       // guitar  
    "⚽ Kick it into the goal!",                             // soccer  
    "⛰️ Tall, rocky, and hard to climb",                    // mountain  
    "🌊 Big blue and salty",                                 // ocean  
    "📖 Full of pages and stories",                          // book  
    "🎬 Lights, camera, action!",                            // movie  
    "🎮 Play this with a controller",                        // game  
    "🔥 Puffy treat you roast over a fire",                  // marshmallow  
    "🌋 A mountain that erupts!",                            // volcano  
    "🧹 Sucks up all the dirt",                              // vacuum  
    "🦄 Magical horse with a horn",                          // unicorn  
    "🐉 Mythical fire-breathing creature",                   // dragon  
    "🤖 Beep boop, artificial helper",                       // robot  
    "🚀 Flies to outer space",                               // spaceship  
    "🌮 Crunchy shell with tasty filling",                   // taco  
    "🍣 Rice and fish rolled up",                            // sushi  
    "🍝 Italian noodles with sauce",                         // pasta  
    "🍔 Bun, patty, and everything nice",                    // burger  
    "🥗 Greens in a bowl",                                   // salad  
    "🍰 Often joked about during holidays",                  // fruitcake  
    "🍩 Round with a hole in the middle",                   // donut  
    "🧁 Frosted mini cake",                                  // cupcake  
    "🧇 Crispy and square breakfast treat",                  // waffle  
    "🍪 Santa's favorite snack",                             // cookie  
    "🍫 Fudgy square of goodness",                           // brownie  
    "🍰 Rich and creamy dessert",                            // cheesecake  
    "🍮 Wiggles and jiggly sweet",                           // pudding  
    "🍬 Small, colorful, and chewy",                         // jellybean  
    "🍭 Swirly sweet on a stick",                            // lollipop  
    "🍬 General name for sweet treats",                      // candy  
    "🍒 Small, red, and often on top of sundaes",            // cherry  
    "🍇 Purple or green clusters",                           // grape  
    "🥝 Fuzzy outside, green inside",                        // kiwi  
    "🥭 Tropical orange fruit",                              // mango  
    "🍑 Juicy and fuzzy-skinned",                            // peach  
    "🍐 Green and shaped like a bulb",                       // pear  
    "🍑 Purple fruit, rhymes with 'drum'",                   // plum  
    "🍓 Small, red, and covered in seeds",                   // strawberry  
    "🍉 Juicy summer fruit with black seeds",                // watermelon  
    "Mountains with milk",                                   // boobies
};

        int index = rand.nextInt(hintList.length);
        String secretWord = wordList[index];
        String hint = hintList[index];

        char[] guessedWord = new char[secretWord.length()];
        for (int i = 0; i < guessedWord.length; i++) {
            guessedWord[i] = '_';
        }

        int lives = 6;
        boolean[] guessedLetters = new boolean[26];
        boolean wordGuessed = false;
        int hintsLeft = 3;

        System.out.println("💀 Welcome to HANGMAN with HINTS!");
        System.out.println("You can guess a *letter*, the *full word*, or type 'hint' to get a clue.");

        while (lives > 0 && !wordGuessed) {
            printHangman(lives);

            System.out.print("\nWord: ");
            for (char c : guessedWord) {
                System.out.print(c + " ");
            }

            System.out.println("\nLives left: " + lives + " | Hints left: " + hintsLeft);
            System.out.print("Your move (letter / full word / hint): ");
            String guessInput = input.nextLine().toLowerCase();

            if (guessInput.equals("hint")) {
                if (hintsLeft > 0) {
                    System.out.println("🧠 Hint: " + hint);
                    hintsLeft--;
                } else {
                    System.out.println("🚫 No hints left!");
                }
                continue;
            }

            if (guessInput.length() == 1) {
                char guess = guessInput.charAt(0);

                if (guess < 'a' || guess > 'z') {
                    System.out.println("❌ Invalid input. Only letters please!");
                    continue;
                }

                if (guessedLetters[guess - 'a']) {
                    System.out.println("⚠️ You already guessed that letter!");
                    continue;
                }

                guessedLetters[guess - 'a'] = true;
                boolean correct = false;

                for (int i = 0; i < secretWord.length(); i++) {
                    if (secretWord.charAt(i) == guess && guessedWord[i] == '_') {
                        guessedWord[i] = guess;
                        correct = true;
                    }
                }

                if (!correct) {
                    lives--;
                    System.out.println("😵 Wrong letter! The noose tightens...");
                } else {
                    System.out.println("✅ Nice guess!");
                }

            } else {
                // Full word guess
                if (guessInput.equals(secretWord)) {
                    wordGuessed = true;
                    guessedWord = secretWord.toCharArray();
                } else {
                    lives--;
                    System.out.println("🪓 Incorrect word guess! You lose a life.");
                }
            }

            if (String.valueOf(guessedWord).equals(secretWord)) {
                wordGuessed = true;
            }
        }

        if (wordGuessed) {
            System.out.println("\n🎉 YOU WIN! The word was: " + secretWord);
        } else {
            printHangman(0);
            System.out.println("\n💀 GAME OVER. The word was: " + secretWord);
        }
    }
}