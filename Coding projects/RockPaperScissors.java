import java.util.Scanner;
import java.util.Random;

public class RockPaperScissors {
    public static void main(String[] args) {
        Scanner input = new Scanner(System.in);
        Random rand = new Random();

        String[] options = {"rock", "paper", "scissors"};
        String computerChoice = options[rand.nextInt(3)];

        System.out.println("🪨📄✂️ Welcome to Rock, Paper, Scissors!");
        System.out.print("iType rock, paper, or scissors: ");
        String userChoice = input.nextLine().toLowerCase();

        System.out.println("Computer chose: " + computerChoice);

        if (userChoice.equals(computerChoice)) {
            System.out.println("It's a tie!");
        } else if (
            (userChoice.equals("rock") && computerChoice.equals("scissors")) ||
            (userChoice.equals("paper") && computerChoice.equals("rock")) ||
            (userChoice.equals("scissors") && computerChoice.equals("paper"))
        ) {
            System.out.println("You win! 🎉");
        } else if (
            (userChoice.equals("rock") || userChoice.equals("paper") || userChoice.equals("scissors"))
        ) {
            System.out.println("You lose! 😭");
        } else {
            System.out.println("Invalid input. Try again!");
        }
    }
}