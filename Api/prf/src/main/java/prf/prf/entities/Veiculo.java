package prf.prf.entities;

import jakarta.persistence.*;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import lombok.Data;

import java.time.LocalDate;
import java.util.List;

/**
 * @version 0.1
 *
 * @author kauan-teles
 * STATUS: CONCLUÍDO
 */

@Entity
@Table(name = "veiculo")
@Data
public class Veiculo {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id_veiculo")
    private Long id;

    @Column(name = "codigo_veiculo", unique = true)
    private Long codigoVeiculo;



    @Column(name = "ano_fabricacao")
    private Integer anoFabricacao;

    @Column(name = "marca", length = 50)
    private String marca;

    @Column(name = "tipo_veiculo", length = 50)
    private String tipoVeiculo;


    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "id_acidente")
    private Acidente acidente;

    @OneToMany(mappedBy = "veiculo")
    private List<Pessoa> pessoasNoVeiculo;
}
